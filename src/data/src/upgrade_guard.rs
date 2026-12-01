//! FORK: keeps a way back before an upgrade that can not be undone.
//!
//! A new minor version (0.37 -> 0.38) converts the Hiqlite files in place on its first start: the
//! Raft log gets a new format, the cache is dropped, and the migrations change the schema. The old
//! image can not start on that data any more, so the only way back is a copy of the data dir made
//! BEFORE that start.
//!
//! This runs before Hiqlite opens anything. When the data dir holds data of an older minor version:
//!
//! 1. `UPGRADE_BACKUP_DIR=/path` (a mounted volume): the whole data dir is copied there, the copy
//!    is checked, a `RESTORE.txt` explains the way back, then the start continues.
//! 2. else, when Hiqlite's S3 backups are configured (`s3_*` / `HQL_S3_*`): a backup in Hiqlite's
//!    own format goes to the same bucket, named `{backup_file_prefix}-pre-upgrade-{new version}_
//!    {node_id}_{ts}.sqlite`. It sits next to the daily backups, the old version can restore it
//!    with `HQL_BACKUP_RESTORE=s3:<name>`, and no cleanup job ever deletes it (it does not match
//!    their exact name pattern). The upload is read back and compared before the start continues.
//! 3. else `UPGRADE_WITHOUT_BACKUP=true`: continue without a copy (you made a snapshot yourself).
//! 4. else: the start is refused and nothing has been changed.
//!
//! The copy is a complete, consistent backup because nothing is running yet: the database, the
//! Raft logs and their metadata are copied together. A copy of `hiqlite.db` alone is not one.
//!
//! Postgres is not covered (use `pg_dump`). In a cluster every node copies its own data dir.

use crate::entity::db_version::DbVersion;
use cryptr::{EncValue, FileReader, FileWriter, S3Reader, S3Writer, StreamReader, StreamWriter};
use hiqlite::NodeConfig;
use hiqlite::rusqlite::{Connection, OpenFlags, OptionalExtension};
use hiqlite::s3::S3Config;
use rauthy_common::constants::RAUTHY_VERSION;
use rauthy_common::is_hiqlite;
use rauthy_common::utils::deserialize;
use semver::Version;
use std::fmt::Write as _;
use std::io::Read as _;
use std::path::{Path, PathBuf};
use std::time::Instant;
use std::{env, fs};
use tracing::{error, info, warn};

const ENV_DIR: &str = "UPGRADE_BACKUP_DIR";
const ENV_SKIP: &str = "UPGRADE_WITHOUT_BACKUP";
const LOG: &str = "Upgrade guard:";

/// The `_metadata` row Hiqlite 0.15 (Rauthy 0.37) writes into every backup: an empty
/// `StateMachineData` in legacy bincode (no applied log, no membership, no snapshot). Its restore
/// refuses a backup without it. Checked against a backup made by 0.37.2-custom.10.
const META_HQL_0_15: [u8; 19] = [0; 19];

/// What the existing database says about the version that wrote it.
#[derive(Debug, Default)]
struct Found {
    /// `db_version`, the Rauthy version without our `-custom.N`
    version: Option<Version>,
    /// `fork_build_id`, the image version, e.g. `0.37.2-custom.10`
    build: Option<String>,
}

impl Found {
    fn describe(&self) -> String {
        match (&self.build, &self.version) {
            (Some(b), _) => b.clone(),
            (None, Some(v)) => v.to_string(),
            (None, None) => "an unknown version".to_string(),
        }
    }
}

fn app_build() -> String {
    env::var("RAUTHY_BUILD_ID")
        .ok()
        .filter(|s| !s.is_empty())
        .unwrap_or_else(|| RAUTHY_VERSION.to_string())
}

/// Reads both markers from the `config` table, read-only. Hiqlite is not running yet, nothing
/// writes, and a read-only connection neither checkpoints nor changes the database or its WAL.
///
/// The one file a reader touches is SQLite's shared-memory index (`-shm`): the first reader after
/// a shutdown rebuilds it. It holds no data, but the guard promises an unchanged data dir, so the
/// index is saved before and written back byte for byte afterwards.
fn read_found(db: &Path) -> Result<Found, String> {
    keep_shm(db, || read_markers(db))
}

/// Runs `f`, which reads `db`, and writes SQLite's `-shm` index back as it was before.
fn keep_shm<T>(db: &Path, f: impl FnOnce() -> Result<T, String>) -> Result<T, String> {
    let mut shm = db.as_os_str().to_owned();
    shm.push("-shm");
    let shm = PathBuf::from(shm);
    let saved = fs::read(&shm).ok();

    let res = f();

    if let Some(bytes) = saved
        && fs::read(&shm).ok().as_deref() != Some(bytes.as_slice())
    {
        fs::write(&shm, bytes).map_err(|e| format!("cannot restore {}: {e}", shm.display()))?;
    }
    res
}

/// The connection is dropped when this returns, before `read_found()` restores the index.
fn read_markers(db: &Path) -> Result<Found, String> {
    let conn = Connection::open_with_flags(
        db,
        OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_NO_MUTEX,
    )
    .map_err(|e| format!("cannot open {} read-only: {e}", db.display()))?;
    let get = |id: &str| -> Result<Option<Vec<u8>>, String> {
        conn.query_row("SELECT data FROM config WHERE id = ?1", [id], |r| r.get(0))
            .optional()
            .map_err(|e| format!("cannot read `{id}` from {}: {e}", db.display()))
    };
    let version = get("db_version")?
        .and_then(|bytes| deserialize::<DbVersion>(&bytes).ok())
        .map(|v| v.version);
    let build = get("fork_build_id")?.and_then(|b| String::from_utf8(b).ok());
    Ok(Found { version, build })
}

fn files(dir: &Path, out: &mut Vec<(PathBuf, u64)>) -> std::io::Result<()> {
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let path = entry.path();
        let typ = entry.file_type()?;
        if typ.is_dir() {
            files(&path, out)?;
        } else if typ.is_file() {
            out.push((path, entry.metadata()?.len()));
        }
    }
    Ok(())
}

fn mb(bytes: u64) -> String {
    format!("{:.1} MB", bytes as f64 / 1_000_000.0)
}

/// Copies the whole data dir into `<backup_dir>/rauthy-data-<from>-<timestamp>/data` and checks
/// the copy. Returns the directory of the backup.
fn backup(
    data_dir: &Path,
    db_rel: &Path,
    backup_dir: &Path,
    found: &Found,
) -> Result<PathBuf, String> {
    let backup_dir = backup_dir
        .canonicalize()
        .map_err(|e| format!("{ENV_DIR}={} is not usable: {e}", backup_dir.display()))?;
    let data_abs = data_dir
        .canonicalize()
        .map_err(|e| format!("data dir {} is not usable: {e}", data_dir.display()))?;
    if backup_dir.starts_with(&data_abs) || data_abs.starts_with(&backup_dir) {
        return Err(format!(
            "{ENV_DIR}={} and the data dir {} must not contain each other",
            backup_dir.display(),
            data_abs.display()
        ));
    }

    let stamp = chrono::Utc::now().format("%Y%m%d-%H%M%S");
    let from = found.describe().replace(['/', ' '], "_");
    let target = backup_dir.join(format!("rauthy-data-{from}-{stamp}"));
    let target_data = target.join("data");

    let mut list = Vec::new();
    files(&data_abs, &mut list).map_err(|e| format!("cannot list {}: {e}", data_abs.display()))?;
    let total: u64 = list.iter().map(|(_, s)| s).sum();
    info!(
        "{LOG} copying {} files ({}) from {} to {}",
        list.len(),
        mb(total),
        data_abs.display(),
        target_data.display()
    );

    let started = Instant::now();
    let copy = || -> Result<(), String> {
        for (src, size) in &list {
            let rel = src
                .strip_prefix(&data_abs)
                .expect("listed below the data dir");
            let dst = target_data.join(rel);
            if let Some(parent) = dst.parent() {
                fs::create_dir_all(parent)
                    .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
            }
            let copied =
                fs::copy(src, &dst).map_err(|e| format!("cannot copy {}: {e}", src.display()))?;
            if copied != *size {
                return Err(format!(
                    "{}: copied {copied} bytes, expected {size}",
                    src.display()
                ));
            }
        }
        // the copy must read back as the same version
        let check = read_found(&target_data.join(db_rel))?;
        if check.version != found.version || check.build != found.build {
            return Err(format!(
                "the copy reads as {}, the original as {}",
                check.describe(),
                found.describe()
            ));
        }
        Ok(())
    };
    if let Err(err) = copy() {
        // a half copy must never look like a backup
        let _ = fs::remove_dir_all(&target);
        return Err(err);
    }

    let mut readme = String::new();
    let _ = writeln!(
        readme,
        "Backup of a Rauthy data dir, made by the upgrade guard before the first start of a new version.\n\n\
         Data of:      {}\n\
         Upgraded to:  {}\n\
         Made at:      {} (UTC)\n\
         Original dir: {}\n\
         Files:        {} ({})\n\n\
         The new version converts the Hiqlite files in place: the old image can not start on the\n\
         upgraded data dir. To go back:\n\n\
         1. Stop Rauthy (every node).\n\
         2. Move the upgraded data dir away (keep it until the rollback works).\n\
         3. Copy the `data` directory next to this file to the data dir (`HQL_DATA_DIR`), with the\n\
            owner and permissions Rauthy runs as.\n\
         4. Start the old image again: ghcr.io/julaw-energy/rauthy:{} (same config as before).\n\n\
         Everything written after the upgrade (logins, new users, changes) is not in this backup.\n",
        found.describe(),
        app_build(),
        chrono::Utc::now().format("%Y-%m-%d %H:%M:%S"),
        data_abs.display(),
        list.len(),
        mb(total),
        found
            .build
            .as_deref()
            .unwrap_or("<the version you ran before>"),
    );
    fs::write(target.join("RESTORE.txt"), readme)
        .map_err(|e| format!("cannot write RESTORE.txt: {e}"))?;

    info!(
        "{LOG} backup complete and checked in {:.1}s: {} (reads back as {})",
        started.elapsed().as_secs_f32(),
        target.display(),
        found.describe()
    );
    Ok(target)
}

fn same_content(a: &Path, b: &Path) -> Result<bool, String> {
    let open =
        |p: &Path| fs::File::open(p).map_err(|e| format!("cannot open {}: {e}", p.display()));
    let (mut fa, mut fb) = (open(a)?, open(b)?);
    let (mut ba, mut bb) = (vec![0u8; 1 << 20], vec![0u8; 1 << 20]);
    loop {
        let na = fa.read(&mut ba).map_err(|e| e.to_string())?;
        let mut nb = 0;
        while nb < na {
            let n = fb.read(&mut bb[nb..na]).map_err(|e| e.to_string())?;
            if n == 0 {
                return Ok(false);
            }
            nb += n;
        }
        if ba[..na] != bb[..na] {
            return Ok(false);
        }
        if na == 0 {
            return Ok(fb.read(&mut bb[..1]).map_err(|e| e.to_string())? == 0);
        }
    }
}

/// A backup in Hiqlite's format, pushed to the bucket of the regular S3 backups. Returns the
/// object name. On an error nothing is left behind locally.
async fn backup_s3(
    node_config: &NodeConfig,
    s3: &S3Config,
    db: &Path,
    found: &Found,
) -> Result<String, String> {
    let started = Instant::now();
    let to = app_build().replace(
        |c: char| !(c.is_ascii_alphanumeric() || c == '.' || c == '-'),
        "_",
    );
    let name = format!(
        "{}-pre-upgrade-{to}_{}_{}.sqlite",
        node_config.backup_file_prefix,
        node_config.node_id,
        chrono::Utc::now().timestamp()
    );
    let dir = Path::new(node_config.data_dir.as_ref())
        .join("state_machine")
        .join("backups");
    fs::create_dir_all(&dir).map_err(|e| format!("cannot create {}: {e}", dir.display()))?;
    let local = dir.join(&name);
    let check = dir.join(format!("{name}.check"));
    let local_s = local.to_string_lossy().to_string();
    let check_s = check.to_string_lossy().to_string();

    let res = async {
        info!("{LOG} writing a backup of {} into {local_s}", db.display());
        // `VACUUM INTO` reads the database like any reader and writes only the new file
        keep_shm(db, || {
            let conn = Connection::open_with_flags(
                db,
                OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_NO_MUTEX,
            )
            .map_err(|e| format!("cannot open {} read-only: {e}", db.display()))?;
            conn.execute("VACUUM INTO ?1", [&local_s])
                .map_err(|e| format!("VACUUM INTO {local_s}: {e}"))?;
            Ok(())
        })?;
        {
            let conn =
                Connection::open(&local).map_err(|e| format!("cannot open the backup: {e}"))?;
            conn.execute(
                "REPLACE INTO _metadata (key, data) VALUES ('meta', ?1)",
                [&META_HQL_0_15[..]],
            )
            .map_err(|e| format!("cannot write the Hiqlite metadata into the backup: {e}"))?;
            let ok: String = conn
                .query_row("PRAGMA integrity_check", [], |r| r.get(0))
                .map_err(|e| format!("integrity check of the backup: {e}"))?;
            if ok != "ok" {
                return Err(format!("integrity check of the backup: {ok}"));
            }
        }
        let check_found = read_found(&local)?;
        if check_found.version != found.version || check_found.build != found.build {
            return Err(format!(
                "the backup reads as {}, the original as {}",
                check_found.describe(),
                found.describe()
            ));
        }
        let size = fs::metadata(&local).map(|m| m.len()).unwrap_or(0);

        info!(
            "{LOG} encrypting and uploading {} to S3 as `{name}`",
            mb(size)
        );
        EncValue::encrypt_stream(
            StreamReader::File(FileReader {
                path: &local_s,
                print_progress: false,
            }),
            StreamWriter::S3(S3Writer {
                bucket: &s3.bucket,
                object: &name,
            }),
        )
        .await
        .map_err(|e| format!("upload to S3: {e}"))?;

        info!("{LOG} reading `{name}` back from S3 to compare it");
        EncValue::decrypt_stream(
            StreamReader::S3(S3Reader {
                bucket: &s3.bucket,
                object: &name,
                print_progress: false,
            }),
            StreamWriter::File(FileWriter {
                path: &check_s,
                overwrite_target: true,
            }),
        )
        .await
        .map_err(|e| format!("reading the upload back from S3: {e}"))?;
        if !same_content(&local, &check)? {
            return Err("the backup read back from S3 differs from the one uploaded".to_string());
        }
        Ok(size)
    }
    .await;

    let _ = fs::remove_file(&check);
    match res {
        Ok(size) => {
            info!(
                "{LOG} S3 backup complete and checked in {:.1}s: `{name}` ({}), a local copy stays \
                 in {}",
                started.elapsed().as_secs_f32(),
                mb(size),
                dir.display()
            );
            Ok(name)
        }
        Err(err) => {
            let _ = fs::remove_file(&local);
            Err(err)
        }
    }
}

/// Must run before `DB::init()`. Never returns when the start has to be refused.
pub async fn check(node_config: &NodeConfig) {
    if !is_hiqlite() {
        return;
    }
    let data_dir = Path::new(node_config.data_dir.as_ref());
    let db_rel = Path::new("state_machine")
        .join("db")
        .join(node_config.filename_db.as_ref());
    let db = data_dir.join(&db_rel);
    if !db.exists() {
        info!(
            "{LOG} no database in {} yet, a new one is created, nothing to back up",
            data_dir.display()
        );
        return;
    }

    let app = Version::parse(RAUTHY_VERSION).expect("RAUTHY_VERSION is valid semver");
    let found = match read_found(&db) {
        Ok(found) => found,
        Err(err) => {
            // without knowing the version, an upgrade has to be assumed
            warn!("{LOG} {err}");
            Found::default()
        }
    };

    if let Some(v) = &found.version
        && (v.major, v.minor) >= (app.major, app.minor)
    {
        info!(
            "{LOG} the data in {} is from {}, this is {}: no storage upgrade, no backup needed",
            data_dir.display(),
            found.describe(),
            app_build()
        );
        return;
    }

    warn!(
        "{LOG} the data in {} is from {}. This is {}. Its first start converts the data dir \
         in place (Hiqlite log format, cache, schema), and the old version can NOT start on it \
         afterwards.",
        data_dir.display(),
        found.describe(),
        app_build()
    );

    if let Some(dir) = env::var(ENV_DIR).ok().filter(|s| !s.trim().is_empty()) {
        match backup(data_dir, &db_rel, Path::new(dir.trim()), &found) {
            Ok(target) => {
                info!(
                    "{LOG} the way back is described in {}. Continuing with the upgrade.",
                    target.join("RESTORE.txt").display()
                );
            }
            Err(err) => {
                error!(
                    "{LOG} the backup failed, the start is refused and the data dir is \
                     unchanged: {err}"
                );
                std::process::exit(1);
            }
        }
        return;
    }

    if let Some(s3) = &node_config.s3_config {
        info!("{LOG} {ENV_DIR} is not set, using the bucket of the regular Hiqlite S3 backups");
        match backup_s3(node_config, s3, &db, &found).await {
            Ok(name) => {
                info!(
                    "{LOG} the way back: stop Rauthy, start the old image with \
                     HQL_BACKUP_RESTORE=s3:{name} once (the old version needs its S3 settings and \
                     encryption keys as before), then remove HQL_BACKUP_RESTORE again. Continuing \
                     with the upgrade."
                );
            }
            Err(err) => {
                error!(
                    "{LOG} the S3 backup failed, the start is refused and the data dir is \
                     unchanged: {err}"
                );
                std::process::exit(1);
            }
        }
        return;
    }

    if env::var(ENV_SKIP)
        .map(|v| v.trim().eq_ignore_ascii_case("true"))
        .unwrap_or(false)
    {
        warn!(
            "{LOG} {ENV_SKIP}=true: upgrading WITHOUT a backup made by Rauthy. Only a backup or \
             snapshot you made yourself leads back to {}.",
            found.describe()
        );
        return;
    }

    error!(
        "{LOG} start refused, nothing has been changed. Choose one and start again:\n  \
         - {ENV_DIR}=/path/to/a/mounted/volume  Rauthy copies the whole data dir there first and \
         writes RESTORE.txt (needs about as much free space as the data dir)\n  \
         - the S3 settings of Hiqlite's backups (s3_url, s3_bucket, ... / HQL_S3_*)  Rauthy pushes \
         a backup into that bucket first\n  \
         - {ENV_SKIP}=true  continue without, if you made a backup or volume snapshot yourself\n\
         To stay on {} instead, start that image again.",
        found.describe()
    );
    std::process::exit(1);
}
