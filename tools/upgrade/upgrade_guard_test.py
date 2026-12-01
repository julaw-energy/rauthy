#!/usr/bin/env python3
"""
Tests the upgrade guard (src/data/src/upgrade_guard.rs) and the rollback it makes possible, on one database:

  upgrade_guard_test.py WORKDIR OLD_IMAGE NEW_IMAGE [--users N]

  1  OLD_IMAGE on an empty database, seeded through the API, every table filled (big_data_test.py), restarted,
     row counts + admin answers recorded
  2  NEW_IMAGE without any setting       -> must refuse to start, every file of the data dir unchanged
  3  NEW_IMAGE with an unusable backup dir -> must refuse, data unchanged
  4  OLD_IMAGE again                      -> must still start (the data really is untouched)
  5  NEW_IMAGE with UPGRADE_BACKUP_DIR    -> backup + RESTORE.txt, the copy equals the data dir, upgrade, healthy
  6  NEW_IMAGE again                      -> no second backup ("no storage upgrade")
  7  rollback: the backup's data dir back in place, OLD_IMAGE -> healthy, the same rows and answers as in step 4
  8  NEW_IMAGE with UPGRADE_WITHOUT_BACKUP=true on the rolled back data -> upgrades, warns

Every container runs in its own network namespace (see big_data_test.py).
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import big_data_test as b  # noqa: E402

OK = True


def check(cond, what):
    global OK
    b.log(f"    {'ok  ' if cond else 'FAIL'} {what}")
    if not cond:
        OK = False


def hashes(d: Path):
    out = {}
    for f in sorted(d.rglob("*")):
        if f.is_file():
            out[str(f.relative_to(d))] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def guard_lines(text):
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    lines, inside = [], False
    for ln in text.splitlines():
        if "Upgrade guard:" in ln:
            lines.append(ln)
            inside = True
        elif inside and ln.startswith(("  ", "- ", "To stay")):  # continuation of a multi-line guard message
            lines.append(ln)
        else:
            inside = False
    for ln in lines:
        b.log("      | " + ln.strip()[:220])
    return "\n".join(lines)


def run_until_exit(image, work, env=None, mounts=(), secs=90):
    """Starts the image and returns (healthy, exited, exit_code, log)."""
    b.start(image, work, env, mounts)
    end = time.time() + secs
    while time.time() < end:
        st = b.sh("docker", "inspect", "-f", "{{.State.Running}} {{.State.ExitCode}}", b.NAME, check=False)
        running, code = (st.stdout.split() + ["", ""])[:2]
        if running != "true":
            logs = b.sh("docker", "logs", b.NAME, check=False)
            b.sh("docker", "rm", "-f", b.NAME, check=False)
            return False, True, int(code or -1), logs.stdout + logs.stderr
        try:
            import urllib.request
            with urllib.request.urlopen(f"{b.BASE}/health", timeout=3) as r:
                if r.status == 200 and b'"db_healthy":true' in r.read():
                    return True, False, None, None
        except Exception:
            pass
        time.sleep(1)
    return False, False, None, b.stop(work, "timeout")


def counts_now():
    h = b.Hql()
    h.login()
    return b.counts(h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("old_image")
    ap.add_argument("new_image")
    ap.add_argument("--users", type=int, default=500)
    a = ap.parse_args()
    work = Path(a.work).resolve()
    data = work / "data"
    data.mkdir(parents=True, exist_ok=False)
    (work / "config.src.toml").write_text(
        b.sh("git", "-C", str(b.REPO), "show", "v0.37.2-custom.10:config-test.toml").stdout)
    backup = work / "backup"
    backup.mkdir()

    b.log(f"[1] {a.old_image}: seed")
    b.start(a.old_image, work)
    assert b.wait_healthy(), "old image not healthy"
    user_ids, clients = b.seed(a.users)
    h = b.Hql()
    h.login()
    b.clone_all(h, 1)
    b.fill_empty(h)
    b.stop(work, "1-seed")
    b.start(a.old_image, work)
    assert b.wait_healthy()
    b.stop(work, "1-restart")
    h0 = hashes(data)
    b.log(f"    {len(h0)} files in the data dir")

    b.log(f"[2] {a.new_image} without a backup setting")
    healthy, exited, code, text = run_until_exit(a.new_image, work)
    g = guard_lines(text or "")
    check(exited and code != 0, f"refused to start (exit code {code})")
    check("start refused, nothing has been changed" in g, "the log says why and what to set")
    check(hashes(data) == h0, "every file of the data dir is unchanged")

    b.log(f"[3] {a.new_image} with {b'UPGRADE_BACKUP_DIR'.decode()} pointing to a missing directory")
    healthy, exited, code, text = run_until_exit(a.new_image, work, {"UPGRADE_BACKUP_DIR": "/nowhere"})
    g = guard_lines(text or "")
    check(exited and code != 0, f"refused to start (exit code {code})")
    check("the backup failed" in g, "the log says the backup failed")
    check(hashes(data) == h0, "every file of the data dir is unchanged")

    b.log(f"[4] {a.old_image} again on the untouched data")
    b.start(a.old_image, work)
    check(b.wait_healthy(), "the old image starts")
    c_before = counts_now()
    snap_before = b.snapshot_api(user_ids, clients)
    b.stop(work, "4-old")
    h1 = hashes(data)
    b.log(f"    {sum(c_before.values())} rows in {len(c_before)} tables")

    b.log(f"[5] {a.new_image} with UPGRADE_BACKUP_DIR")
    t0 = time.time()
    healthy, exited, code, text = run_until_exit(
        a.new_image, work, {"UPGRADE_BACKUP_DIR": "/backup"}, [(backup, "/backup")], secs=300)
    check(healthy, f"upgraded and healthy after {time.time() - t0:.0f}s")
    text = b.stop(work, "5-upgrade")
    g = guard_lines(text)
    check("backup complete and checked" in g, "the log reports the checked backup")
    dirs = sorted(p for p in backup.iterdir() if p.is_dir())
    check(len(dirs) == 1, f"one backup directory: {[p.name for p in dirs]}")
    if dirs:
        bdir = dirs[0]
        check((bdir / "RESTORE.txt").is_file(), "RESTORE.txt written")
        b.log("      " + (bdir / "RESTORE.txt").read_text().replace("\n", "\n      ")[:1500])
        check(hashes(bdir / "data") == h1, "the backup is byte for byte the data dir before the upgrade")
    check(hashes(data) != h1, "the data dir itself was upgraded")

    b.log(f"[6] {a.new_image} again (already upgraded)")
    healthy, exited, code, text = run_until_exit(
        a.new_image, work, {"UPGRADE_BACKUP_DIR": "/backup"}, [(backup, "/backup")])
    check(healthy, "healthy")
    g = guard_lines(b.stop(work, "6-again"))
    check("no storage upgrade, no backup needed" in g, "the log says no backup is needed")
    check(len([p for p in backup.iterdir() if p.is_dir()]) == 1, "no second backup")

    b.log("[7] rollback: the backup back in place, the old image")
    shutil.move(str(data), str(work / "data.upgraded"))
    shutil.copytree(dirs[0] / "data", data)
    b.start(a.old_image, work)
    check(b.wait_healthy(), "the old image starts on the restored backup")
    c_rb = counts_now()
    snap_rb = b.snapshot_api(user_ids, clients)
    text = b.stop(work, "7-rollback")
    diff = {t: (n, c_rb.get(t)) for t, n in c_before.items() if c_rb.get(t) != n and t not in ("audit_log", "events")}
    check(not diff, f"the same row count in every table {diff or ''}")
    check(c_rb.get("_migrations") == c_before.get("_migrations"),
          f"_migrations is the old one ({c_rb.get('_migrations')})")
    d = b.compare(snap_before, snap_rb)
    check(not d, f"the same admin answers as before the upgrade {d[:3] if d else ''}")
    probs = [p for p in b.log_problems(text) if "scim" not in p.lower() and "DEV DATA" not in p]
    check(not probs, f"no errors in the old image's log {probs[:3] if probs else ''}")

    b.log(f"[8] {a.new_image} with UPGRADE_WITHOUT_BACKUP=true on the rolled back data")
    healthy, exited, code, text = run_until_exit(a.new_image, work, {"UPGRADE_WITHOUT_BACKUP": "true"}, secs=300)
    check(healthy, "upgraded and healthy")
    g = guard_lines(b.stop(work, "8-nobackup"))
    check("upgrading WITHOUT a backup" in g, "the log warns that there is no backup")

    b.log("\nRESULT: " + ("ok" if OK else "FAILED"))
    sys.exit(0 if OK else 1)


if __name__ == "__main__":
    main()
