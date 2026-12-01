#!/usr/bin/env python3
"""
Tests the S3 path of the upgrade guard: without UPGRADE_BACKUP_DIR, but with Hiqlite's S3 backup settings, the new
image pushes a pre-upgrade backup into that bucket, and the old image restores it.

  s3_guard_test.py WORKDIR OLD_IMAGE NEW_IMAGE [--users N]

A throw-away MinIO (minio/minio) and the Rauthy containers share a private docker network; nothing reaches a real
bucket or the host network.

  1  OLD_IMAGE with S3 settings, seeded; a regular Hiqlite backup is made (its `_metadata` row is the reference)
  2  NEW_IMAGE with an unreachable S3 endpoint -> refused, data unchanged
  3  NEW_IMAGE with S3                         -> backup `<prefix>-pre-upgrade-<version>_<node>_<ts>.sqlite` in the
                                                  bucket next to the regular ones, upgraded, healthy
  4  rollback: OLD_IMAGE on an EMPTY data dir with HQL_BACKUP_RESTORE=s3:<name> -> the same rows and admin answers
     as before the upgrade
"""
import argparse
import json
import re
import shutil
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import big_data_test as b  # noqa: E402
import upgrade_guard_test as g  # noqa: E402

NET = "rauthy-s3-guard"
MINIO = "rauthy-s3-guard-minio"
MINIO_IMAGE = "minio/minio:RELEASE.2025-04-22T22-12-26Z"
BUCKET = "rauthy-backups"
S3 = {
    "HQL_S3_URL": f"http://{MINIO}:9000",
    "HQL_S3_BUCKET": BUCKET,
    "HQL_S3_REGION": "local",
    "HQL_S3_PATH_STYLE": "true",
    "HQL_S3_KEY": "guardtestkey",
    "HQL_S3_SECRET": "guardtestsecret123",
}


def bucket_objects():
    out = b.sh("docker", "exec", MINIO, "sh", "-c", f"ls -1 /data/{BUCKET} 2>/dev/null", check=False).stdout
    return sorted(x for x in out.split() if x)


def hiqlite_backup():
    """POST /backup on the Hiqlite API of the running node (0.15: X-API-SECRET; 0.17: Bearer)."""
    req = urllib.request.Request(f"http://127.0.0.1:{b.HQL_API}/backup", data=b"", method="POST")
    req.add_header("X-API-SECRET", "SuperSecureSecret1337")
    req.add_header("Authorization", "Bearer SuperSecureSecret1337")
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("old_image")
    ap.add_argument("new_image")
    ap.add_argument("--users", type=int, default=300)
    a = ap.parse_args()
    work = Path(a.work).resolve()
    data = work / "data"
    data.mkdir(parents=True, exist_ok=False)
    (work / "config.src.toml").write_text(
        b.sh("git", "-C", str(b.REPO), "show", "v0.37.2-custom.10:config-test.toml").stdout)

    b.sh("docker", "rm", "-f", MINIO, check=False)
    b.sh("docker", "network", "rm", NET, check=False)
    b.sh("docker", "network", "create", NET)
    try:
        b.sh("docker", "run", "-d", "--name", MINIO, "--network", NET,
             "-e", f"MINIO_ROOT_USER={S3['HQL_S3_KEY']}", "-e", f"MINIO_ROOT_PASSWORD={S3['HQL_S3_SECRET']}",
             "--entrypoint", "sh", MINIO_IMAGE, "-c", f"mkdir -p /data/{BUCKET} && minio server /data")
        time.sleep(4)
        run(a, work, data)
    finally:
        b.sh("docker", "rm", "-f", b.NAME, check=False)
        b.sh("docker", "rm", "-f", MINIO, check=False)
        b.sh("docker", "network", "rm", NET, check=False)
    b.log("\nRESULT: " + ("ok" if g.OK else "FAILED"))
    sys.exit(0 if g.OK else 1)


def run(a, work, data):
    check = g.check
    b.log(f"[1] {a.old_image} with S3 backups: seed, one regular backup")
    b.start(a.old_image, work, S3, network=NET)
    assert b.wait_healthy(), "old image not healthy"
    user_ids, clients = b.seed(a.users)
    h = b.Hql()
    h.login()
    b.clone_all(h, 1)
    b.fill_empty(h)
    b.stop(work, "1-seed")
    b.start(a.old_image, work, S3, network=NET)
    assert b.wait_healthy()
    check(hiqlite_backup() == 200, "a regular Hiqlite backup was made")
    time.sleep(4)
    c_before = g.counts_now()
    snap_before = b.snapshot_api(user_ids, clients)
    b.stop(work, "1-old")
    regular = bucket_objects()
    check(any(re.fullmatch(r"backup_node_1_\d+\.sqlite", o) for o in regular), f"regular backup in the bucket: {regular}")
    local = sorted((data / "state_machine/backups").glob("backup_node_1_*.sqlite"))
    if local:
        meta = sqlite3.connect(str(local[-1])).execute("SELECT data FROM _metadata WHERE key='meta'").fetchone()[0]
        b.log(f"    the regular backup's _metadata row: {len(meta)} bytes {meta.hex()}")
        check(meta == bytes(19), "it is the 19 zero bytes the guard writes (META_HQL_0_15)")
    h0 = g.hashes(data)

    b.log(f"[2] {a.new_image} with an unreachable S3 endpoint")
    bad = dict(S3, HQL_S3_URL="http://nowhere.invalid:9000")
    healthy, exited, code, text = g.run_until_exit(a.new_image, work, bad)
    b.log("      | " + "\n      | ".join(l.strip()[:200] for l in (text or "").splitlines()
                                       if "Upgrade guard" in l or "S3" in l)[-1200:])
    # Hiqlite 0.17 tests the bucket while it reads the config, before the guard runs: the start aborts there
    check(exited and code != 0, f"refused to start (exit code {code})")
    check(g.hashes(data) == h0, "every file of the data dir is unchanged")

    b.log(f"[3] {a.new_image} with S3 and no UPGRADE_BACKUP_DIR")
    healthy, exited, code, text = run_net(a.new_image, work, S3)
    check(healthy, "upgraded and healthy")
    gl = g.guard_lines(b.stop(work, "3-upgrade"))
    check("S3 backup complete and checked" in gl, "the log reports the checked S3 backup")
    objs = bucket_objects()
    pre = [o for o in objs if "-pre-upgrade-" in o]
    b.log(f"    bucket: {objs}")
    check(len(pre) == 1 and re.fullmatch(r"backup_node-pre-upgrade-[0-9A-Za-z.\-]+_1_\d+\.sqlite", pre[0]),
          f"one pre-upgrade backup next to the regular ones: {pre}")

    b.log("[4] rollback from S3 into an empty data dir with the old image")
    shutil.move(str(data), str(work / "data.upgraded"))
    data.mkdir()
    b.start(a.old_image, work, dict(S3, HQL_BACKUP_RESTORE=f"s3:{pre[0]}" if pre else "s3:none"), network=NET)
    ok = b.wait_healthy()
    text = b.stop(work, "4-restore")
    check(ok, "the old image restored the S3 backup and started")
    check("Database backup validation passed" in text or "Given backup check ok" in text,
          "Hiqlite validated the backup (metadata + integrity check)")
    b.start(a.old_image, work, S3, network=NET)  # a normal start, without HQL_BACKUP_RESTORE
    check(b.wait_healthy(), "the old image starts normally afterwards")
    c_rb = g.counts_now()
    snap_rb = b.snapshot_api(user_ids, clients)
    b.stop(work, "4-old")
    skip = ("audit_log", "events", "_metadata", "sessions", "login_locations", "user_login_states")
    diff = {t: (n, c_rb.get(t)) for t, n in c_before.items() if c_rb.get(t) != n and t not in skip}
    check(not diff, f"the same row count in every table {diff or ''}")
    # an S3 backup holds the database only; the IP blacklist of 0.37 lived in Hiqlite's cache
    d = [x for x in b.compare(snap_before, snap_rb) if not x.startswith("/blacklist")]
    check(not d, f"the same admin answers as before the upgrade, except the IP blacklist {d[:3] if d else ''}")


def run_net(image, work, env):
    b.start(image, work, env, network=NET)
    return (b.wait_healthy(300), None, None, None)


if __name__ == "__main__":
    main()
