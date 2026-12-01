# Upgrading a Hiqlite Instance

This page has two parts: the upgrade to **0.38** (Rauthy 0.38 with Hiqlite 0.17), and, further down, the older move
from upstream 0.37 to this fork.

## Upgrading to 0.38 (from 0.37.2-custom.10)

The first start of 0.38 **converts the data dir in place**. The data stays in the same files, there is no second copy
and no new path:

| In the data dir | On the first 0.38 start |
|---|---|
| `state_machine/db/hiqlite.db` (+ `-wal`, `-shm`): users, clients, everything | same files, the migrations add 4 columns (`clients.consent`, `clients.actor_same_client`, `auth_providers.claim_mappings`, `auth_providers.hide_login`) |
| `logs/`: the Raft log | same files, new entries in the new log format |
| `logs_cache/`, `state_machine_cache/`: the cache | dropped and created again, the cache's log grows from 2 to 8 MiB |

After that start **the 0.37 image cannot start on the data dir any more**. The way back is a copy made before it.
That is what the upgrade guard is for.

### The Upgrade Guard

Before Hiqlite opens a file, Rauthy reads which version wrote the data (read-only). When the data is of an older minor
version, it does not start until there is a way back. Every step is in the log, starting with `Upgrade guard:`. The
first that applies wins:

| # | When | What happens |
|---|---|---|
| 1 | `UPGRADE_BACKUP_DIR=/backup` is set | The whole data dir is copied to `/backup/rauthy-data-<old version>-<time>/data`, the copy is read back, a `RESTORE.txt` is written next to it, then the upgrade runs. If the copy fails (no space, no permission), the start is refused and the half copy is removed. |
| 2 | Hiqlite's S3 backups are configured (`s3_url`, `s3_bucket`, ... in `[cluster]`, or `HQL_S3_*`) | A backup in Hiqlite's own format goes into **the same bucket as the daily backups**, encrypted like them, named `backup_node-pre-upgrade-<new version>_<node id>_<time>.sqlite`. It is downloaded again and compared before the upgrade runs. A local copy stays in `state_machine/backups/`. If the upload or the check fails, the start is refused and the local file is removed. |
| 3 | `UPGRADE_WITHOUT_BACKUP=true` | Upgrades without a copy, with a warning. Only for when you made a backup or volume snapshot yourself. |
| 4 | none of these | **The start is refused, nothing is changed.** The log says which version the data is from and what to set. |

In the bucket the pre-upgrade backup sorts right next to the daily ones:

```text
backup_node-pre-upgrade-0.38.0-custom.1-rc.3_1_1796151759.sqlite   <- the last state of 0.37, before the upgrade
backup_node_1_1796151751.sqlite                                     <- a daily backup
```

Hiqlite's cleanup only deletes names of the exact daily pattern (`backup_node_<id>_<time>.sqlite`), so the pre-upgrade
backup is **never deleted automatically**. Delete it yourself once 0.38 has run long enough.

> [!WARNING]
> With S3 settings, 0.38 tests the bucket at startup (new in Hiqlite 0.17) and **does not start at all when the bucket is
> unreachable** or the keys are wrong. The data dir is not touched in that case, but check that the bucket answers
> before you upgrade. custom.10 did not test it.

- The directory must be a **mounted volume** outside the data dir, writable by the container user (`10001` in our
  image), with about as much free space as the data dir.
- Reading the version changes nothing in the data dir. SQLite rebuilds its shared-memory index (`hiqlite.db-shm`, no
  data in it) on the first read after a shutdown; the guard saves that file before and writes it back after.
- The copy is a real backup because nothing runs while it is made: the database, the Raft log and their metadata are
  copied together. A copy of `hiqlite.db` alone is **not**: restoring one makes the node fail.
- From the second start on the data is 0.38. The guard logs one line ("no storage upgrade, no backup needed") and
  makes no further copies. You can leave the setting in place.
- A new, empty data dir needs nothing.
- Postgres is not covered. Make a `pg_dump` before the upgrade.
- In a cluster every node copies its own data dir.

A first start with a backup logs this (from the test run of `0.38.0-custom.1-rc.2`, a 38 MB data dir):

```text
WARN Upgrade guard: the data in /app/data is from 0.37.2-custom.10. This is 0.38.0-custom.1-rc.2. Its first start converts the data dir in place (Hiqlite log format, cache, schema), and the old version can NOT start on it afterwards.
INFO Upgrade guard: copying 13 files (38.3 MB) from /app/data to /backup/rauthy-data-0.37.2-custom.10-20261201-172818/data
INFO Upgrade guard: backup complete and checked in 0.0s: /backup/rauthy-data-0.37.2-custom.10-20261201-172818 (reads back as 0.37.2-custom.10)
INFO Upgrade guard: the way back is described in /backup/rauthy-data-0.37.2-custom.10-20261201-172818/RESTORE.txt. Continuing with the upgrade.
```

Without a setting:

```text
WARN  Upgrade guard: the data in /app/data is from 0.37.2-custom.10. This is 0.38.0-custom.1-rc.2. Its first start converts the data dir in place (Hiqlite log format, cache, schema), and the old version can NOT start on it afterwards.
ERROR Upgrade guard: start refused, nothing has been changed. Choose one and start again:
  - UPGRADE_BACKUP_DIR=/path/to/a/mounted/volume  Rauthy copies the whole data dir there first and writes RESTORE.txt (needs about as much free space as the data dir)
  - UPGRADE_WITHOUT_BACKUP=true  continue without, if you made a backup or volume snapshot yourself
To stay on 0.37.2-custom.10 instead, start that image again.
```

Every later start:

```text
INFO Upgrade guard: the data in /app/data is from 0.38.0-custom.1-rc.2, this is 0.38.0-custom.1-rc.2: no storage upgrade, no backup needed
```

### Steps

1. **Be on a 0.37 fork release** (custom.10) that has started cleanly once.
2. **Write down the active IP blacklist** (Admin UI → Blacklist). It lives in Hiqlite's cache, which 0.17 drops:
   0.38 starts with an empty blacklist.
3. **Check the config** against the new startup checks in `CHANGELOG_CUSTOM.md` (Breaking), and switch anything that
   calls the Hiqlite API to `Authorization: Bearer <secret>`.
4. **Choose the backup:** mount a backup volume and set `UPGRADE_BACKUP_DIR`, or rely on the S3 bucket of your daily
   backups (check that it answers), or set `UPGRADE_WITHOUT_BACKUP=true` after your own snapshot.
5. **Stop every node** (`docker stop -t 30`), switch the image, start the nodes one by one. A 0.38 node refuses to
   start while an old one is reachable.
6. Watch the log for the `Upgrade guard:` lines and the migrations 38 to 40, log in, check the admin UI.
7. If you use forward auth: invalidate all sessions (Admin UI → Sessions).
8. Keep the backup and the old image until 0.38 has run for a while.

### Going Back to 0.37

**From the copy in `UPGRADE_BACKUP_DIR`** (`RESTORE.txt` in the backup has the exact steps and the image to use):

1. Stop Rauthy (every node).
2. Move the upgraded data dir away. Keep it until the rollback works.
3. Copy the backup's `data` directory in place of the data dir, owned by the container user
   (`cp -a`, or `chown -R 10001:10001`).
4. Start the old image (for example `ghcr.io/julaw-energy/rauthy:0.37.2-custom.10`) with the same config.

**From the S3 backup** (the log of the upgrade names it, so does the bucket):

1. Stop Rauthy (every node).
2. Move the upgraded data dir away and create an empty one (owned by the container user).
3. Start the old image once with `HQL_BACKUP_RESTORE=s3:backup_node-pre-upgrade-..._1_<time>.sqlite`, with the same S3
   settings and encryption keys as before. Hiqlite downloads it, checks it and puts it in place.
4. Remove `HQL_BACKUP_RESTORE` again and restart, otherwise the backup is restored at every start.

Either way, everything written after the upgrade (logins, new users, changes) is not in the backup. An S3 backup holds
the database only: the IP blacklist of 0.37, which lived in the cache, is empty after that rollback. The data dir copy
keeps it.

### What Was Tested

- **A large custom.10 database** (`tools/upgrade/big_data_test.py`): 933,261 rows in 66 tables, 187 MB. 0.38 was started
  on it twice. No table lost a row, and the admin API answered the same as on custom.10. That covers users, clients,
  access rules, required data, typed attributes, providers, API keys and PAM. The only difference is the empty IP
  blacklist.
- **The guard and the rollback** (`tools/upgrade/upgrade_guard_test.py`):
  - With no setting, or with a backup directory that does not exist, 0.38 refuses to start, and every file of the
    data dir stays byte for byte the same. custom.10 still starts on it afterwards.
  - With `UPGRADE_BACKUP_DIR`, the backup is byte for byte the data dir before the upgrade, and the second start makes
    no new copy.
  - After a rollback from that backup, custom.10 starts with the same rows and the same admin answers.
- **The S3 path and the rollback from S3** (`tools/upgrade/s3_guard_test.py`, a throw-away MinIO):
  - The pre-upgrade backup lands next to a regular custom.10 backup.
  - It carries the same Hiqlite metadata row as a backup made by custom.10.
  - custom.10 restored it from S3 into an empty data dir. Hiqlite's validation passed (metadata and integrity check),
    and every table had the same row count and the same admin answers. The one exception is the IP blacklist, see
    above.
  - With an unreachable bucket, 0.38 refused to start and the data dir stayed unchanged.
- **A restore of a real 0.37 Hiqlite backup** into 0.38 (`HQL_BACKUP_RESTORE=file:...`).

Before the production upgrade, rehearse on a **copy of the production data dir** with the real config
(`tools/upgrade/data_copy_test.py`, every container in its own network so it cannot reach live nodes).

## Upgrading Upstream 0.37 to This Fork (0.37.2-custom.N)

This build adds features (users' connected apps, typed attributes, channels, message templates, settings in the
database, required client data, ...). An existing Rauthy v0.37 database moves to it in place: the build carries 8 new
migrations of its own and applies them at the first start. They only **add** tables and columns, nothing is dropped
or rewritten, and your users, clients, passkeys, roles and groups are not touched.

Our migrations are kept **apart from upstream's**: they live in `migrations_fork/`, are numbered from 1, 15 so far (see [Building and Releasing This Fork](building_the_image.md#fork-migrations)) and are tracked
in their own table `_fork_migrations`. Hiqlite refuses to start when its applied migrations are not exactly a prefix of
the built-in ones, so sharing upstream's numbering would make every migration that upstream adds collide with ours.
Upstream's table `_migrations` stays exactly as upstream has it, so upstream releases can be merged without touching
the database.

`tools/upgrade/hiqlite_upgrade.py` (Python 3, nothing to install) adds the safety around that: a consistent snapshot,
a check of what would happen, a rehearsal on a throw-away copy, and a before / after comparison of your data.

### 1. Snapshot the Live Database

Works while the instance runs, and gives one consistent file:

```bash
python3 tools/upgrade/hiqlite_upgrade.py snapshot /path/to/rauthy_data /safe/place/before-upgrade.sqlite
```

The data dir of the container belongs to the container user (`10001`), so your own user cannot read it. Run the script
as root (`sudo python3 ...`), or without installing anything, in a throw-away container that has Python:

```bash
docker run --rm -v /path/to/rauthy_data:/data:ro -v $PWD/tools/upgrade:/t:ro -v /safe/place:/out python:3-slim \
    python /t/hiqlite_upgrade.py snapshot /data /out/before-upgrade.sqlite
```

The file holds everything, password hashes and encrypted secrets included. Protect it like the database itself. It is
also the file you restore from if you ever want to go back (see below).

### 2. See What Would Happen

```bash
python3 tools/upgrade/hiqlite_upgrade.py inspect /safe/place/before-upgrade.sqlite
```

It checks that the file is intact, lists the upstream and the fork migrations that will be applied, and **blocks** if the
database was written by a newer build, or if an already applied migration differs from the one in this build (an applied
migration must never be edited).

### 3. Rehearse on a Copy

```bash
# the binary of the new image
docker create --name rauthy_new <your image> && docker cp rauthy_new:/app/rauthy ./rauthy_new && docker rm rauthy_new

python3 tools/upgrade/hiqlite_upgrade.py rehearse /safe/place/before-upgrade.sqlite \
    --bin ./rauthy_new --cwd /dir/with/your/config --env-file prod.env
```

The rehearsal restores the snapshot into a temporary data dir (the official `HQL_BACKUP_RESTORE` path), starts the new
build on free local ports, waits for the health check, stops it and compares. `PASS` means: it started, all migrations
are applied, the integrity check is fine and no row of any permanent table was lost. Your original is never touched.

On the copy it cancels open bulk message jobs, removes the SMTP and channel settings and the failed SCIM / back-channel
logout retries, and blanks `SMTP_URL`, so nothing is sent to real users. Event notifications (Slack, Matrix) that are set
in a **config file** cannot be switched off from outside: use a config without them for the rehearsal.

### 4. Check Your Config

- A channel that still uses the removed **`notifyd`** driver (`CHANNEL_SMS_DRIVER=notifyd` in the environment) stops
  Rauthy from starting. Use `webhook`. A `notifyd` channel stored in the database stays disabled until you choose a new
  driver.
- `[channels.whatsapp]` in the config file is ignored. Create the channel in the admin UI (Config → Channels).
- At the first start, SMTP, the channels, user fields, session / token lifetimes and the app name from your config / env
  are **copied once into the database** and are managed in the admin UI from then on. Keys you do not change can stay
  in the config.

### 5. Upgrade

The storage directory that the running container mounts (it holds the Hiqlite database, its raft logs / WAL and the
snapshots) is upgraded **in place**: the new image is started on the same mount. Hiqlite opens the existing logs and
state, applies the 8 missing migrations inside the database and carries on. Tested with the built image: a restore of a
v0.37.2 database applied migrations 36 to 43, and a second start on the same data dir found "nothing to migrate".

1. Stop the old container gracefully (`docker stop -t 30`), so Hiqlite flushes and closes its logs.
2. Copy the whole data dir (`cp -a rauthy_data rauthy_data.before`). This is your quickest way back.
3. Start the new image with the same mount, the same config and the same secrets and encryption keys. The migrations
   are applied at startup and logged (`Applying database migration 36 user_gender` ...).
4. Log in, open the admin UI, check **Config → Channels** and send a test message.

If you prefer to start from the snapshot in a fresh data dir, set `HQL_BACKUP_RESTORE=file:/app/data/restore.sqlite`
(with the snapshot copied there) for the first start, and **remove it again** afterwards, or the snapshot is restored
over and over.

### Going Back

Stop the new container, put `rauthy_data.before` (or the snapshot, via `HQL_BACKUP_RESTORE`) back and start the old
image. Anything written after the upgrade is lost with it. Do not start an upstream image on an upgraded database: this
is not tested.

### For Maintainers

- Our migrations go into `migrations_fork/hiqlite` and `migrations_fork/postgres` (same number, same name), numbered
  1, 2, 3 ... at the end. Never edit one after it was deployed: its hash is checked and Rauthy refuses to start.
- Never put our changes into upstream's `migrations/` folders. When you merge upstream, its migrations arrive there and
  nothing collides.
- A development database from the first version of this fork has our 8 migrations as 36-43 (Hiqlite) / V31-V38
  (Postgres) in upstream's table. At the first start they are adopted once: recorded in `_fork_migrations` and removed
  from upstream's table.
- Rehearsed with the script: (1) a database rebuilt to the state of upstream v0.37.2 (migration 35): the 8 fork
  migrations applied and all rows were kept; (2) a database with the early 36-43 numbering: adopted, then "nothing to
  migrate". The Postgres code path compiles and is not rehearsed: test it against a copy before using Postgres.
