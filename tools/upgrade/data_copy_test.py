#!/usr/bin/env python3
"""
Walks a COPY of an existing Hiqlite data directory through a list of images and compares the row count of every
table after each hop. Use it to rehearse an upgrade on real data (dev data, or a copy of production).

  data_copy_test.py SRC_DATA_DIR WORKDIR IMAGE [IMAGE ...]

  SRC_DATA_DIR   the Hiqlite data dir to copy (it is never written to). A live dir is copied like a crash would leave it.
  WORKDIR        a new, empty directory for the copy and the logs (hopN.log)

The config is `config-test.toml` (via chain_test.py). Its encryption keys must be the ones the data was written with,
otherwise the JWKs cannot be decrypted: edit the copied `WORKDIR/config.toml` for production data.

Every container runs in its OWN network namespace: the copied data keeps the node addresses it was written with
(for example localhost:8200), and on the host network it would connect to whatever node runs there with the same
secret. Never change this to `--network host`.

Checks per hop: the container gets healthy, `/oidc/certs` (the JWKs decrypt) and the discovery answer, the log has no
panic / bincode / migration error, and which table counts changed.
"""
import glob
import json
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path("/home/tendo/RustroverProjects/rauthy")
sys.path.insert(0, str(REPO / "tools/upgrade"))
import chain_test as ct  # noqa: E402

src_data = Path(sys.argv[1])
work = Path(sys.argv[2])
images = sys.argv[3:]
data = work / "data"
if not data.exists():
    shutil.copytree(src_data, data)
conf = ct.config_for(work)


def start_isolated(image, data, conf, db):
    """Own network namespace: the data's stored node address (localhost:8200) must not reach the running dev node."""
    import os
    ct.sh("docker", "rm", "-f", ct.NAME, check=False)
    ct.sh("docker", "run", "-d", "--name", ct.NAME, "-p", f"127.0.0.1:{ct.PORT}:{ct.PORT}",
          "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{data}:/app/data", "-v", f"{conf}:/app/config.toml:ro",
          *ct.env_args(db), image, "serve", "-c", "/app/config.toml")


ct.start = start_isolated


def counts():
    snap = work / "snap.db"
    src = glob.glob(str(data / "state_machine/db/hiqlite.db"))[0]
    for suf in ("", "-wal", "-shm"):
        p = Path(src + suf)
        if p.exists():
            shutil.copy(p, str(snap) + suf)
    c = sqlite3.connect(str(snap))
    names = [r[0] for r in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
    out = {n: c.execute(f'select count(*) from "{n}"').fetchone()[0] for n in names}
    out["_migrations.max"] = c.execute("select max(id) from _migrations").fetchone()[0]
    c.close()
    return out


def get(path):
    req = urllib.request.Request(f"http://localhost:{ct.PORT}{path}", headers={"User-Agent": "devdata-hop"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read()[:2000]
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:300]


before = counts()
print("before:", json.dumps(before, sort_keys=True))
ok_all = True
for i, img in enumerate(images):
    print(f"\n[{i}] {img}", flush=True)
    ct.start(img, data, conf, "hiqlite")
    ok, why = ct.wait_healthy(120)
    logs = ct.sh("docker", "logs", ct.NAME, check=False)
    (work / f"hop{i}.log").write_text(logs.stdout + logs.stderr)
    if not ok:
        print("   NOT HEALTHY:", why)
        print((logs.stdout + logs.stderr)[-2500:])
        ok_all = False
        break
    st, body = get("/auth/v1/oidc/certs")
    keys = json.loads(body).get("keys", []) if st == 200 else []
    print(f"   jwks: {st}, {len(keys)} keys")
    st, _ = get("/auth/v1/.well-known/openid-configuration")
    print(f"   discovery: {st}")
    probs = ct.log_problems()
    for p in probs:
        print("   LOG:", p)
    ct.sh("docker", "stop", "-t", "20", ct.NAME, check=False)
    time.sleep(1)
    after = counts()
    diff = {k: (before.get(k), after.get(k)) for k in sorted(set(before) | set(after)) if before.get(k) != after.get(k)}
    print("   changed:", json.dumps(diff))
    before = after
ct.sh("docker", "rm", "-f", ct.NAME, check=False)
print("\nDONE", "ok" if ok_all else "FAILED")
