# Upgrade tools

Scripts that check an upgrade before it reaches a real server. Python 3 and Docker, nothing to install. Every script
that starts images on a **copy** of data runs each container in its own network namespace: copied data keeps the node
addresses it was written with, and on the host network it would connect to a running node with the same secret.

| Script | What it answers |
|---|---|
| `big_data_test.py WORK OLD NEW` | Does a **large** database of `OLD` survive the upgrade to `NEW`? Fills a fresh database through the API (users, clients, access rules, attributes, providers, logins, ...), copies every table through Raft, fills the tables only a session can write, then starts `NEW` twice. Compares every table's row count, the admin API answers and the logs. `--users`, `--clone` set the size. |
| `upgrade_guard_test.py WORK OLD NEW` | Does the **upgrade guard** keep a way back? `NEW` must refuse without a setting (data byte for byte unchanged), make a checked backup with `UPGRADE_BACKUP_DIR`, make no second one later, and `OLD` must start on the restored backup with the same rows and answers. |
| `s3_guard_test.py WORK OLD NEW` | The **S3 path** of the guard, against a throw-away MinIO on a private network: the pre-upgrade backup lands next to a regular one, an unreachable bucket refuses the start, and `OLD` restores the backup from S3 with the same rows and answers. |
| `data_copy_test.py SRC WORK IMG...` | Rehearsal on a **copy of real data** (dev or production): walks the copy through the images and compares the row counts, JWKs and logs. Edit `WORK/config.toml` to the real encryption keys first. |
| `chain_test.py [--db postgres]` | Walks one database through a chain of releases (upstream 0.37.2, custom.4, .6, .7, ... the candidate). |
| `hiqlite_upgrade.py` | Snapshot, inspect and rehearse for the move from upstream 0.37 to the fork (see the book). |
| `ldap_smoke.py` | Smoke test of the read-only LDAP server. |

Results of the 0.38 upgrade tests are in `ROADMAP_CUSTOM.md` and the book page *Upgrading a Hiqlite Instance*.

Never start an image on a copy of production data with `--network host`, and never on the live data dir.
