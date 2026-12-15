#!/usr/bin/env python3
"""
Fills a fresh Hiqlite database of one image with a lot of data in (nearly) every table, then upgrades it to another
image and checks that nothing is lost:

  big_data_test.py WORKDIR FROM_IMAGE TO_IMAGE [--users N] [--clone K]

  WORKDIR     a new, empty directory (data, config, logs, snapshots of the API answers)
  FROM_IMAGE  e.g. ghcr.io/julaw-energy/rauthy:0.37.2-custom.10 (what production runs)
  TO_IMAGE    the candidate, e.g. rauthy-custom:0.38-migtest

Phase 1  FROM_IMAGE on an empty data dir, its own network namespace (ports 18081 and 18210 on 127.0.0.1 only).
Phase 2  seed through the real API: groups, roles, scopes, typed attributes, users with values and attributes, clients
         with access rules / required data / themes, providers, API keys, KV, PAM, ToS, blacklist, logins (password
         grant -> refresh tokens, login states, connected apps, events), and the audit log all of this writes.
Phase 3  bulk: every table is copied K more times through Raft SQL (the Hiqlite dashboard), with the keys prefixed
         `cN_`, children follow their cloned parents. Tables still empty get hand-written rows.
Phase 4  record the row count of every table and the answers of all admin list endpoints, stop FROM_IMAGE.
Phase 5  TO_IMAGE twice on the same data. After each start: health, JWKs, no panic / migration error in the log, every
         table's row count, and the admin list answers compared to phase 4 (the same items; new fields are fine).

The config is the `config-test.toml` of the tag `v0.37.2-custom.10`, used for both images (production keeps its own
config across the upgrade too).
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import http.cookiejar
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
PORT = 18081
HQL_API = 18210
BASE = f"http://127.0.0.1:{PORT}/auth/v1"
NAME = "rauthy-bigdata"
SECRET = "bigdatabigdatabigdatabigdatabigdatabigdatabigdatabigdatabigdata0"
PWD = "Seed-Passw0rd-Long-2026!"
GROUPS_ALL = ["Blacklist", "Clients", "Events", "Generic", "Groups", "Roles", "Secrets", "Sessions", "Scopes",
              "UserAttributes", "Users", "Pam", "AuthProviders", "ApiKeys"]
NO_CLONE = {"_migrations", "_fork_migrations", "_metadata", "config", "jwks", "settings", "fido_mds_certs",
            "fido_mds_entries", "fido_mds_entry_certs", "fido_mds_metadata"}


def log(*a):
    print(*a, flush=True)


def sh(*args, check=True):
    res = subprocess.run(args, capture_output=True, text=True)
    if check and res.returncode != 0:
        raise RuntimeError(f"{' '.join(args)}\n{res.stdout}{res.stderr}")
    return res


# ---------------------------------------------------------------------------------------------------- container
def start(image, work: Path, extra_env=None, mounts=(), network=None):
    sh("docker", "rm", "-f", NAME, check=False)
    cfg = (work / "config.src.toml").read_text().splitlines()
    if image.startswith("ghcr.io/sebadob/"):
        cfg = [ln for ln in cfg if not ln.strip().startswith("internal_hosts")]
    (work / "config.toml").write_text("\n".join(cfg) + "\n")
    key = {"name": "bigdata", "exp": 4102444800, "secret": {"Plain": SECRET},
           "access": [{"group": g, "access_rights": ["read", "create", "update", "delete"]} for g in GROUPS_ALL]}
    env = {
        "HQL_DATA_DIR": "/app/data",
        "HQL_NODES": f"1 127.0.0.1:18110 127.0.0.1:{HQL_API}",
        "HQL_INSECURE_COOKIE": "true",
        "METRICS_PORT": "19291",
        "LISTEN_PORT_HTTP": str(PORT),
        "PUB_URL": f"localhost:{PORT}",
        "RP_ORIGIN": f"http://localhost:{PORT}",
        "BOOTSTRAP_ADMIN_EMAIL": "admin@localhost",
        "BOOTSTRAP_ADMIN_PASSWORD_PLAIN": "123SuperSafe",
        "BOOTSTRAP_API_KEY": base64.b64encode(json.dumps(key).encode()).decode(),
        "BOOTSTRAP_API_KEY_SECRET": SECRET,
    }
    env.update(extra_env or {})
    args = []
    for k, v in env.items():
        args += ["-e", f"{k}={v}"]
    for host, cont in mounts:
        args += ["-v", f"{host}:{cont}"]
    # its OWN network namespace: never `--network host` (see data_copy_test.py)
    if network:
        args += ["--network", network]
    sh("docker", "run", "-d", "--name", NAME, "-p", f"127.0.0.1:{PORT}:{PORT}", "-p", f"127.0.0.1:{HQL_API}:{HQL_API}",
       "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{work}/data:/app/data",
       "-v", f"{work}/config.toml:/app/config.toml:ro", *args, image, "serve", "-c", "/app/config.toml")


def wait_healthy(secs=300):
    end = time.time() + secs
    while time.time() < end:
        if sh("docker", "inspect", "-f", "{{.State.Running}}", NAME, check=False).stdout.strip() != "true":
            return False
        try:
            with urllib.request.urlopen(f"{BASE}/health", timeout=3) as r:
                if r.status == 200 and b'"db_healthy":true' in r.read():
                    return True
        except Exception:
            pass
        time.sleep(1.5)
    return False


def stop(work: Path, label: str):
    sh("docker", "stop", "-t", "60", NAME, check=False)
    logs = sh("docker", "logs", NAME, check=False)
    (work / f"{label}.log").write_text(logs.stdout + logs.stderr)
    sh("docker", "rm", "-f", NAME, check=False)
    return logs.stdout + logs.stderr


def norm(ln):
    """a log line without time, ids and numbers, to compare the kinds of messages of two runs"""
    ln = re.sub(r"^\S+\s+", "", ln.strip())
    return re.sub(r"[0-9A-Za-z_-]{16,}|\d+", "#", ln)[:160]


def log_problems(text):
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    bad = []
    for ln in text.splitlines():
        low = ln.lower()
        if "Upgrade guard:" in ln:
            continue  # its warning about the storage upgrade is expected
        if "panicked" in low or "bincode" in low:
            bad.append(ln.strip()[:240])
        elif " ERROR " in ln:
            bad.append(ln.strip()[:240])
        elif " WARN " in ln and ("migrat" in low or "schema" in low or "snapshot" in low or "corrupt" in low) \
                and "found already applied migration" not in low:
            bad.append(ln.strip()[:240])
    return bad


# ---------------------------------------------------------------------------------------------------- rauthy API
def api(method, path, body=None, raw=None, ctype=None, auth=True):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(f"{BASE}{path}", data=data, method=method)
    if auth:
        req.add_header("Authorization", f"API-Key bigdata${SECRET}")
    req.add_header("User-Agent", "big-data-test")
    if data is not None:
        req.add_header("Content-Type", ctype or "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            try:
                return r.status, (json.loads(b) if b else None)
            except ValueError:
                return r.status, b
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:300]


FAILS = {}


def must(what, res, ok=(200, 201, 202)):
    code, body = res
    if code not in ok:
        FAILS.setdefault(what, 0)
        FAILS[what] += 1
        if FAILS[what] <= 2:
            log(f"    ! {what}: {code} {str(body)[:200]}")
    return body if code in ok else None


# ---------------------------------------------------------------------------------------------------- hiqlite SQL
class Hql:
    def __init__(self):
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def _req(self, path, data, ctype):
        r = urllib.request.Request(f"http://127.0.0.1:{HQL_API}/dashboard/api{path}", data=data, method="POST")
        r.add_header("sec-fetch-site", "same-origin")
        r.add_header("Content-Type", ctype)
        try:
            with self.op.open(r, timeout=300) as resp:
                b = resp.read()
                return resp.status, (json.loads(b) if b else None)
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(errors="replace")[:400]

    def login(self):
        # '123SuperMegaSafe' is the dashboard password of config-test.toml
        st, b = self._req("/session", urllib.parse.urlencode({"password": "123SuperMegaSafe", "pow": ""}).encode(),
                          "application/x-www-form-urlencoded")
        if st != 200:
            raise RuntimeError(f"dashboard login: {st} {b}")

    def q(self, sql):
        st, b = self._req("/query", sql.encode(), "text/plain")
        if st != 200:
            raise RuntimeError(f"{st} {b}")
        return b

    def rows(self, sql):
        out = []
        def val(v):
            # {"Text": ..}, {"Integer": ..}, {"Blob": [..]}; SQL NULL comes as the bare string "Null"
            return None if v == "Null" else (list(v.values())[0] if isinstance(v, dict) else v)

        for r in self.q(sql):
            if "columns" in r:  # Hiqlite 0.17.0: [{"columns": [{"name": .., "value": ..}]}]
                out.append({c["name"]: val(c["value"]) for c in r["columns"]})
            else:  # newer Hiqlite (0.38.2 and up): [{"column name": value}]
                out.append({k: val(v) for k, v in r.items()})
        return out


def tables(h):
    return [r["name"] for r in h.rows("SELECT name FROM sqlite_master WHERE type='table' "
                                      "AND name NOT LIKE 'sqlite_%' ORDER BY name")]


def counts(h):
    return {t: h.rows(f'SELECT count(*) AS c FROM "{t}"')[0]["c"] for t in tables(h)}


# ---------------------------------------------------------------------------------------------------- phase 2
def seed(n_users):
    log("  groups, roles, scopes, attributes")
    groups = [f"bd_group_{i:03}" for i in range(300)]
    for g in groups:
        must("group", api("POST", "/groups", {"group": g}))
    roles = [f"bd_role_{i:03}" for i in range(120)]
    for r in roles:
        must("role", api("POST", "/roles", {"role": r}))
    attr_types = ["string", "text", "email", "phone", "verified_email", "verified_phone", "number", "integer",
                  "boolean", "date", "url", "enum", "country", None]
    attrs = []
    for i, typ in enumerate(attr_types * 2):
        name = f"bd_attr_{i:02}"
        body = {"name": name, "desc": f"seeded attribute {i}", "user_editable": i % 2 == 0}
        if typ:
            body["typ"] = typ
        if typ == "enum":
            body["options"] = ["red", "green", "blue"]
        if must("attr", api("POST", "/users/attr", body)) is not None:
            attrs.append((name, typ))
    for i in range(30):
        must("scope", api("POST", "/scopes", {"scope": f"bd_scope_{i:02}",
                                               "attr_include_access": [attrs[i % len(attrs)][0]],
                                               "attr_include_id": [attrs[(i + 1) % len(attrs)][0]]}))

    log("  clients")
    clients = []
    for i in range(150):
        cid = f"bd_client_{i:03}"
        if must("client", api("POST", "/clients", {"id": cid, "name": f"Big Data {i}", "confidential": i % 3 == 0,
                                                  "redirect_uris": [f"https://app{i}.example.com/cb"]})) is None:
            continue
        clients.append(cid)
        upd = {
            "name": f"Big Data {i}", "confidential": i % 3 == 0, "enabled": True,
            "redirect_uris": [f"https://app{i}.example.com/cb"],
            "post_logout_redirect_uris": [f"https://app{i}.example.com/"],
            "allowed_origins": [f"https://app{i}.example.com"],
            "flows_enabled": ["authorization_code", "refresh_token", "password"],
            "access_token_alg": "EdDSA", "id_token_alg": "RS256",
            "auth_code_lifetime": 60, "access_token_lifetime": 1800,
            "scopes": ["openid", "profile", "email", "groups", f"bd_scope_{i % 30:02}"],
            "default_scopes": ["openid"], "challenges": None if i % 3 == 0 else ["S256"],
            "force_mfa": False, "client_uri": f"https://app{i}.example.com", "contacts": [f"ops{i}@example.com"],
            "restrict_group_prefix": None, "claims_at_root": False,
        }
        if i % 5 == 1:
            upd["scim"] = {"bearer_token": f"scimToken{i:03}", "base_uri": f"http://127.0.0.1:9/scim{i}",
                           "sync_groups": True, "group_sync_prefix": "bd_"}
        # with SCIM the save answers 500 because the first sync to the fake endpoint fails; the config is stored
        must("client update", api("PUT", f"/clients/{cid}", upd), ok=(200, 500) if "scim" in upd else (200,))
        if i % 2 == 0:
            must("access rules", api("PUT", f"/clients/{cid}/access_rules", {"rules": [
                {"field": "email_verified", "op": "eq", "value": True, "message": "Verify your email first"},
                {"field": "groups", "op": "in", "value": [groups[i % len(groups)]]},
            ]}))
            must("required fields", api("PUT", f"/clients/{cid}/required_fields",
                                        {"fields": ["given_name", "family_name", "phone"]}))
        if i % 5 == 0:
            must("theme", api("PUT", f"/theme/{cid}", {"client_id": cid,
                "light": {"text": [0, 0, 10], "text_high": [0, 0, 0], "bg": [0, 0, 100],
                          "bg_high": [0, 0, 94], "action": [30, 90, 50], "accent": [210, 80, 45],
                          "error": [0, 80, 45], "btn_text": "white", "theme_sun": "#ffcc00",
                          "theme_moon": "#2b2b2b"},
                "dark": {"text": [0, 0, 94], "text_high": [0, 0, 100], "bg": [0, 0, 8],
                         "bg_high": [0, 0, 16], "action": [30, 90, 50], "accent": [210, 80, 45],
                         "error": [0, 80, 45], "btn_text": "white", "theme_sun": "#ffcc00",
                         "theme_moon": "#2b2b2b"},
                "border_radius": "5px"}))

    log("  dynamic clients")
    for i in range(3):
        must("dyn client", api("POST", "/clients_dyn", {"redirect_uris": [f"https://dyn{i}.example.com/cb"],
                                                         "grant_types": ["authorization_code"],
                                                         "client_name": f"Dyn {i}"}, auth=False), ok=(200, 201, 429))
    log("  auth providers")
    for i in range(12):
        must("provider", api("POST", "/providers/create", {
            "name": f"Big Data Provider {i}", "typ": "custom", "enabled": i % 2 == 0,
            "issuer": f"https://idp{i}.example.com", "authorization_endpoint": f"https://idp{i}.example.com/authorize",
            "token_endpoint": f"https://idp{i}.example.com/token",
            "userinfo_endpoint": f"https://idp{i}.example.com/userinfo",
            "use_pkce": True, "client_secret_basic": i % 2 == 1, "client_secret_post": False,
            "auto_onboarding": False, "auto_link": False, "client_id": f"bd{i}", "client_secret": "s3cret-seed",
            "scope": "openid email profile", "trust_mfa": i % 3 == 0,
        }))

    log(f"  {n_users} users")
    t0 = time.time()
    user_ids = []
    for i in range(n_users):
        body = {"email": f"bd.user{i:05}@example.com", "given_name": f"Given{i}", "family_name": f"Family{i}",
                "language": ["en", "de", "fr"][i % 3], "roles": [roles[i % len(roles)], roles[(i * 7) % len(roles)]],
                "groups": [groups[i % len(groups)], groups[(i * 13) % len(groups)]], "tz": "Europe/Berlin"}
        if i % 4 == 0:
            body["preferred_username"] = f"bduser{i:05}"
        u = must("user", api("POST", "/users", body))
        if u:
            user_ids.append(u["id"])
        if i and i % 1000 == 0:
            log(f"    {i} users, {time.time() - t0:.0f}s")

    log("  user values, passwords, attributes (first 400 users)")
    pw_users = []
    for n, uid in enumerate(user_ids[:400]):
        i = n
        upd = {"email": f"bd.user{i:05}@example.com", "given_name": f"Given{i}", "family_name": f"Family{i}",
               "language": "en", "roles": [roles[i % len(roles)]], "groups": [groups[i % len(groups)]],
               "enabled": True, "email_verified": True, "password": PWD,
               "user_values": {"birthdate": "1990-01-15", "gender": ["female", "male", "other"][i % 3],
                               "phone": f"+4915112345{i:03}", "street": f"Main Street {i}", "zip": "10115",
                               "city": "Berlin", "country": "DE", "tz": "Europe/Berlin"}}
        if must("user update", api("PUT", f"/users/{uid}", upd)) is not None:
            pw_users.append((uid, f"bd.user{i:05}@example.com"))
        vals = []
        for name, typ in attrs:
            v = {"string": "some text", "text": "line one\nline two", "email": f"x{i}@example.org",
                 "phone": "+4930123456", "number": 1.5 * i, "integer": i, "boolean": i % 2 == 0,
                 "date": "2020-02-29", "url": "https://example.org", "enum": "green", "country": "DE",
                 None: {"nested": [i, "x"]}}.get(typ)
            if v is not None:
                vals.append({"key": name, "value": v})
        must("user attr values", api("PUT", f"/users/{uid}/attr", {"values": vals}))

    log("  logins (password grant) -> refresh tokens, login states, connected apps, events")
    public = [c for c in clients if int(c[-3:]) % 3 != 0 and int(c[-3:]) % 2 == 1]
    for n in range(1200):
        uid, email = pw_users[n % len(pw_users)]
        cid = public[n % len(public)]
        form = urllib.parse.urlencode({"grant_type": "password", "client_id": cid, "username": email,
                                       "password": PWD, "scope": "openid profile email"}).encode()
        must("login", api("POST", "/oidc/token", raw=form, ctype="application/x-www-form-urlencoded", auth=False))

    log("  api keys, blacklist, tos, kv, pam, events")
    for i in range(25):
        must("api key", api("POST", "/api_keys", {"name": f"bd_key_{i:02}", "exp": 4102444800,
                                                  "access": [{"group": "Users", "access_rights": ["read"]}]}))
    for i in range(60):
        must("blacklist", api("POST", "/blacklist", {"ip": f"10.9.{i // 250}.{i % 250 + 1}",
                                                     "exp": int(time.time() * 1000) + 86400000 * 30}))
    for i in range(10):
        ns = f"bdns{i}"
    for i in range(10):
        must("pam group", api("POST", "/pam/groups", {"name": f"bdpam{i}", "typ": "generic"}))
    st, pg = api("GET", "/pam/groups")
    pam_gids = [g["id"] for g in pg if str(g.get("name", "")).startswith("bdpam")] if st == 200 else []
    for n, (uid, email) in enumerate(pw_users[:60]):
        must("pam user", api("POST", "/pam/users", {"username": f"bdpamuser{n:03}", "email": email,
                                                     "shell": "/bin/bash"}))
    for i in range(20):
        if pam_gids:
            must("pam host", api("POST", "/pam/hosts", {"hostname": f"bd-host-{i:02}", "gid": pam_gids[i % len(pam_gids)],
                                                         "force_mfa": False, "local_password_only": False,
                                                         "notes": "seeded"}))
    for i in range(200):
        must("event", api("POST", "/events/test"))
    return user_ids, clients


# ---------------------------------------------------------------------------------------------------- phase 3
def fk_map(h, t):
    out = h.rows(f"SELECT \"from\" AS f, \"table\" AS t, \"to\" AS c FROM pragma_foreign_key_list('{t}')")
    for f in out:
        if not f["c"]:
            f["c"] = h.rows(f"SELECT name FROM pragma_table_info('{f['t']}') WHERE pk = 1")[0]["name"]
    return out


def clone_all(h, k_max):
    """Copies every table k_max more times. Text keys get the prefix `cK_`, integer keys `+K`; a foreign key gets the
    same change when its parent column was changed, so the clones point to cloned parents."""
    ts = [t for t in tables(h) if t not in NO_CLONE]
    info = {}
    for t in ts:
        cols = h.rows(f"SELECT name, type, pk FROM pragma_table_info('{t}')")
        uniq = set()
        for ix in h.rows(f"SELECT name, \"unique\" AS u, origin FROM pragma_index_list('{t}')"):
            if ix["u"]:
                for c in h.rows(f"SELECT name FROM pragma_index_info('{ix['name']}')"):
                    uniq.add(c["name"])
        info[t] = {"cols": cols, "fks": fk_map(h, t), "uniq": uniq}
    # parents first
    order, left = [], set(ts)
    while left:
        progressed = False
        for t in sorted(left):
            parents = {f["t"] for f in info[t]["fks"] if f["t"] != t and f["t"] in left}
            if not parents:
                order.append(t)
                left.discard(t)
                progressed = True
        if not progressed:
            order += sorted(left)
            break
    changed = {}  # (table, col) -> 'text' | 'int'
    for t in order:
        cols = info[t]["cols"]
        fk_cols = {f["f"]: (f["t"], f["c"]) for f in info[t]["fks"]}
        key_cols = {c["name"] for c in cols if c["pk"]} | info[t]["uniq"]
        plan = {}
        for c in cols:
            name, typ = c["name"], (c["type"] or "").upper()
            if name in fk_cols:
                parent = fk_cols[name]
                if parent in changed:
                    plan[name] = changed[parent]
                continue
            if name in key_cols:
                plan[name] = "int" if "INT" in typ else ("text" if "TEXT" in typ or typ == "" else None)
        plan = {c: m for c, m in plan.items() if m}
        own_keys = [c for c in plan if c in key_cols and c not in fk_cols]
        pk_cols = [c["name"] for c in cols if c["pk"]]
        pk_changes = [c for c in pk_cols if c in plan]
        if not pk_changes and pk_cols:
            log(f"    skip {t}: no key column that can change")
            continue
        for c in own_keys:
            changed[(t, c)] = plan[c]
        n_before = h.rows(f'SELECT count(*) AS c FROM "{t}"')[0]["c"]
        if n_before == 0:
            continue
        err = None
        for k in range(1, k_max + 1):
            sel = []
            for c in cols:
                name = c["name"]
                if plan.get(name) == "text":
                    sel.append(f"CASE WHEN \"{name}\" IS NULL THEN NULL ELSE 'c{k}_' || \"{name}\" END")
                elif plan.get(name) == "int":
                    sel.append(f"\"{name}\" + {k}")
                else:
                    sel.append(f"\"{name}\"")
            names = ", ".join(f'"{c["name"]}"' for c in cols)
            sql = f'INSERT OR IGNORE INTO "{t}" ({names}) SELECT {", ".join(sel)} FROM "{t}" WHERE ' + \
                  (" AND ".join(f"COALESCE(CAST(\"{c}\" AS TEXT), '') NOT GLOB 'c[0-9]_*'" for c in pk_cols
                            if plan.get(c) == "text" and c not in fk_cols)
                   or "1=1")
            try:
                h.q(sql)
            except RuntimeError as e:
                err = str(e)[:200]
                break
        n_after = h.rows(f'SELECT count(*) AS c FROM "{t}"')[0]["c"]
        log(f"    {t}: {n_before} -> {n_after}" + (f"  ERROR {err}" if err else ""))


# ---------------------------------------------------------------------------------------------------- phase 3b
# Tables that only a browser session can write (ToS, KV values, webids, sessions, devices, passkeys, ...) get rows
# in the format the code stores. They point to the cloned users (`c1_...`), never to the users the API answers are
# compared for. Values the code parses strictly (enums, status numbers) use valid values.
# encrypted columns: written through the API only (a made-up value is a corrupted column)
SKIP_FILL = {"_metadata", "settings", "clients_scim", "clients_dyn"}
NOW = int(time.time())
SVG = "3c73766720786d6c6e733d22687474703a2f2f7777772e77332e6f72672f323030302f737667222f3e"  # <svg .../>
SPECIAL = {
    ("sessions", "state"): lambda i: "auth",
    ("sessions", "roles"): lambda i: "bd_role_001,bd_role_002",
    ("sessions", "groups"): lambda i: "bd_group_001",
    ("sessions", "exp"): lambda i: NOW + 86400,
    ("one_time_password", "kind"): lambda i: ["email", "phone", "time"][i % 3],
    ("contact_verifications", "kind"): lambda i: "email",
    ("email_jobs", "status"): lambda i: 1 + i % 2,  # finished or canceled: the scheduler leaves them alone
    ("email_jobs", "filter"): lambda i: "none",
    ("email_jobs", "content_type"): lambda i: "text",
    ("email_jobs", "channel"): lambda i: "email",
    ("email_jobs", "id"): lambda i: i + 1,
    ("pictures", "storage"): lambda i: "db",
    ("pictures", "content_type"): lambda i: "image/svg+xml",
    ("client_logos", "res"): lambda i: "svg",
    ("auth_provider_logos", "res"): lambda i: "svg",
    ("client_logos", "content_type"): lambda i: "image/svg+xml",
    ("auth_provider_logos", "content_type"): lambda i: "image/svg+xml",
    ("failed_scim_tasks", "action"): lambda i: "gs_",
    ("clients_dyn", "token_endpoint_auth_method"): lambda i: "none",
    ("user_consents", "resource"): lambda i: "",
    ("user_consents", "scopes"): lambda i: "openid profile email",
    ("refresh_tokens_devices", "scope"): lambda i: "openid",
    ("tos", "content"): lambda i: f"Terms of service {i}\n" + "Lorem ipsum. " * 100,
    ("tos", "is_html"): lambda i: 0,
    ("tos", "author"): lambda i: "admin@localhost",
    ("kv_values", "value"): lambda i: ("hex", json.dumps({"n": i, "s": "v" * 40}).encode().hex()),
    ("kv_values", "encrypted"): lambda i: 0,
    ("ssh_auth_keys", "typ"): lambda i: "ssh-ed25519",
    ("ssh_auth_keys", "data"): lambda i: "AAAAC3NzaC1lZDI1NTE5AAAAIGq3" + f"{i:010d}",
    ("webids", "custom_triples"): lambda i: None,
    ("devices", "name"): lambda i: f"device {i}",
    ("audit_users", "deleted_at"): lambda i: NOW - i,
}
COUNT = {"tos": 3, "pictures": 200, "client_logos": 100, "auth_provider_logos": 12, "clients_scim": 30,
         "clients_dyn": 30, "failed_scim_tasks": 30, "themes": 30}


def value(t, c, typ, i):
    if (t, c["name"]) in SPECIAL:
        return SPECIAL[(t, c["name"])](i)
    n, typ = c["name"].lower(), (typ or "").upper()
    if "BLOB" in typ:
        return ("hex", SVG if n == "data" else f"{i:032x}")
    if "INT" in typ:
        if n == "id":
            return i + 1
        if n in ("timestamp", "ts", "tos_ts", "ts_added", "created_micros", "client_created_micros"):
            return NOW * 1000 - i * 1000
        if any(k in n for k in ("exp", "until", "scheduled")):
            return NOW + 86400 * 30
        if any(k in n for k in ("created", "updated", "last", "_at", "nbf", "sent", "seen", "registered",
                                "accept", "read_until", "verified")):
            return NOW - i
        if n.startswith("is_") or n in ("enabled", "used", "public", "encrypted", "wheel", "force_mfa", "revoked",
                                        "local_password_only", "expose_email", "anonymized", "user_verified",
                                        "resident_key", "sync_groups", "is_mfa", "opt_until"):
            return i % 2 if n != "opt_until" else None
        return i % 5
    if "email" in n:
        return f"syn{i:05}@example.com"
    if n in ("ip", "peer_ip", "remote_ip", "alias") or n.endswith("_ip"):
        return f"10.1.{i // 250}.{i % 250 + 1}"
    return f"{t[:8]}_{n}_{i:05}"


def lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, tuple):
        return f"x'{v[1]}'"
    if isinstance(v, list):
        return "x'" + bytes(v).hex() + "'"
    if isinstance(v, int):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def fill_empty(h):
    # KV namespaces need a session in the API
    h.q("INSERT OR IGNORE INTO kv_ns (ns, public) VALUES " +
        ", ".join(f"('bdns{i}', {i % 2})" for i in range(10)))
    cnt = counts(h)
    for t in [t for t, n in cnt.items() if n == 0 and t not in SKIP_FILL]:
        cols = h.rows(f"SELECT name, type, pk FROM pragma_table_info('{t}')")
        fks = {f["f"]: f for f in fk_map(h, t)}
        parents = {}
        for col, f in fks.items():
            where = " WHERE id GLOB 'c1_*'" if f["t"] == "users" and f["c"] == "id" else ""
            if f["t"] == "users" and f["c"] == "email":
                where = " WHERE email GLOB 'c1_*'"
            parents[col] = [r["v"] for r in h.rows(f'SELECT "{f["c"]}" AS v FROM "{f["t"]}"{where} LIMIT 3000')]
        if any(not v for v in parents.values()):
            log(f"    {t}: no parent rows, left empty")
            continue
        want = COUNT.get(t, 500)
        if parents:
            # a parent used as the whole key can only be used once
            pk_fk = [c["name"] for c in cols if c["pk"] and c["name"] in fks]
            if pk_fk and all(c["name"] in fks for c in cols if c["pk"]):
                want = min(want, min(len(parents[c]) for c in pk_fk))
        names = ", ".join(f'"{c["name"]}"' for c in cols)
        rows = []
        for i in range(want):
            vals = []
            for c in cols:
                if c["name"] in parents:
                    p = parents[c["name"]]
                    vals.append(lit(p[i % len(p)]))
                else:
                    vals.append(lit(value(t, c, c["type"], i)))
            rows.append("(" + ", ".join(vals) + ")")
        err = None
        for k in range(0, len(rows), 200):
            try:
                h.q(f'INSERT OR IGNORE INTO "{t}" ({names}) VALUES ' + ", ".join(rows[k:k + 200]))
            except RuntimeError as e:
                err = str(e)[:220]
                break
        n = h.rows(f'SELECT count(*) AS c FROM "{t}"')[0]["c"]
        log(f"    {t}: 0 -> {n}" + (f"  ERROR {err}" if err else ""))


# ---------------------------------------------------------------------------------------------------- phase 4/5
LIST_ENDPOINTS = ["/groups", "/roles", "/scopes", "/clients", "/users/attr", "/api_keys", "/blacklist", "/tos",
                  "/kv/ns", "/pam/groups", "/pam/hosts", "/pam/users", "/settings", "/settings/new_users",
                  "/settings/static", "/events/audit/summary", "/oidc/certs"]
POST_LISTS = ["/providers"]


def snapshot_api(user_ids, clients):
    snap = {}
    for p in LIST_ENDPOINTS:
        snap[p] = api("GET", p)
    for p in POST_LISTS:
        snap[p] = api("POST", p)
    # users are paged by the server, read a fixed sample of single users and clients
    for uid in user_ids[::250]:
        snap[f"/users/{uid}"] = api("GET", f"/users/{uid}")
        snap[f"/users/{uid}/attr"] = api("GET", f"/users/{uid}/attr")
    for cid in clients[::10]:
        snap[f"/clients/{cid}"] = api("GET", f"/clients/{cid}")
        snap[f"/clients/{cid}/access_rules"] = api("GET", f"/clients/{cid}/access_rules")
        snap[f"/clients/{cid}/required_fields"] = api("GET", f"/clients/{cid}/required_fields")
    snap["/users?page_size=200"] = api("GET", "/users?page_size=200&offset=0")
    snap["/sessions?page_size=50"] = api("GET", "/sessions?page_size=50&offset=0")
    return snap


def same(a, b, path=""):
    """b may have more keys than a (new fields of the new version); everything in a must be in b, equal."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k, v in a.items():
            if k not in b:
                out.append(f"{path}.{k} missing")
            else:
                out += same(v, b[k], f"{path}.{k}")
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{path} length {len(a)} -> {len(b)}"]
        key = lambda x: json.dumps(x, sort_keys=True)  # noqa: E731
        if all(isinstance(x, dict) for x in a + b):
            idk = next((k for k in ("id", "name", "kid", "ns", "ip", "ts") if all(k in x for x in a + b)), None)
            if idk:
                a, b = sorted(a, key=lambda x: str(x[idk])), sorted(b, key=lambda x: str(x[idk]))
        else:
            a, b = sorted(a, key=key), sorted(b, key=key)
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += same(x, y, f"{path}[{i}]")
        return out[:5]
    return [] if a == b else [f"{path}: {str(a)[:60]} -> {str(b)[:60]}"]


VOLATILE = {"last_seen", "exp", "expires", "last_used", "version", "last_login", "last_access", "last_at",
            "build_time", "now", "uptime"}


def compare(before, after):
    problems = []
    for p, (code, body) in before.items():
        code2, body2 = after.get(p, (None, None))
        if code not in (200, 206):
            continue  # FROM_IMAGE could not answer it either (it needs a session), nothing to compare
        if code2 != code:
            problems.append(f"{p}: {code} -> {code2} {str(body2)[:150]}")
            continue
        strip = lambda x: {k: strip(v) for k, v in x.items() if k not in VOLATILE} if isinstance(x, dict) else \
            [strip(v) for v in x] if isinstance(x, list) else x  # noqa: E731
        d = same(strip(body), strip(body2))
        if d:
            problems.append(f"{p}: " + "; ".join(d[:3]))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("from_image")
    ap.add_argument("to_image")
    ap.add_argument("--users", type=int, default=5000)
    ap.add_argument("--clone", type=int, default=4)
    ap.add_argument("--via", nargs="*", default=[],
                    help="images the data runs through once, in order, between FROM_IMAGE and TO_IMAGE")
    a = ap.parse_args()
    work = Path(a.work).resolve()
    (work / "data").mkdir(parents=True, exist_ok=False)
    cfg = sh("git", "-C", str(REPO), "show", "v0.37.2-custom.10:config-test.toml").stdout
    (work / "config.src.toml").write_text(cfg)

    log(f"[1] {a.from_image} on an empty database")
    start(a.from_image, work)
    if not wait_healthy():
        log(stop(work, "from")[-3000:])
        sys.exit(1)
    log("[2] seeding through the API")
    t0 = time.time()
    user_ids, clients = seed(a.users)
    log(f"    done in {time.time() - t0:.0f}s, failed calls: {FAILS or 'none'}")
    h = Hql()
    h.login()
    log(f"[3] cloning every table {a.clone} more times through Raft")
    clone_all(h, a.clone)
    log("    filling the tables the API key cannot write")
    fill_empty(h)
    c_before = counts(h)
    empty = sorted(t for t, n in c_before.items() if n == 0)
    log(f"    empty tables: {empty or 'none'}")
    log("[4] restart (the SQL phase bypassed Rauthy's cache), then record the API answers")
    from_seed_log = stop(work, "from_seed")
    known = {norm(p) for p in log_problems(from_seed_log)}
    start(a.from_image, work)
    if not wait_healthy():
        log(stop(work, "from")[-3000:])
        sys.exit(1)
    h = Hql()
    h.login()
    c_before = counts(h)
    snap_before = snapshot_api(user_ids, clients)
    (work / "api_before.json").write_text(json.dumps(snap_before, indent=1, default=str))
    (work / "counts_before.json").write_text(json.dumps(c_before, indent=1))
    log(f"    {sum(c_before.values())} rows in {len(c_before)} tables, "
        f"{sum(1 for v in snap_before.values() if v[0] == 200)}/{len(snap_before)} endpoints answer 200")
    probs = log_problems(stop(work, "from"))
    known |= {norm(p) for p in probs}
    log(f"    {len(known)} kinds of error/warning lines in the {a.from_image} logs (also allowed afterwards)")
    for p in sorted(known)[:12]:
        log("      known:", p)
    size = sum(f.stat().st_size for f in (work / "data").rglob("*") if f.is_file())
    log(f"    data dir {size / 1e6:.0f} MB")

    ok = True
    for run, image in enumerate([*a.via, a.to_image, a.to_image], start=1):
        log(f"[5.{run}] {image}")
        t0 = time.time()
        # the upgrade guard (0.38+) refuses old data without a backup location; older images ignore it
        (work / "backup").mkdir(exist_ok=True)
        start(image, work, {"UPGRADE_BACKUP_DIR": "/backup"}, [(work / "backup", "/backup")])
        if not wait_healthy(600):
            log("    NOT HEALTHY")
            log(stop(work, f"to{run}")[-4000:])
            sys.exit(1)
        log(f"    healthy after {time.time() - t0:.0f}s")
        h = Hql()
        try:
            h.login()
            c_after = counts(h)
        except Exception as e:  # the dashboard API may have changed with the new Hiqlite
            log(f"    dashboard not usable ({str(e)[:120]}), counting from a copy of the file instead")
            c_after = None
        snap_after = snapshot_api(user_ids, clients)
        (work / f"api_after{run}.json").write_text(json.dumps(snap_after, indent=1, default=str))
        text = stop(work, f"to{run}")
        if c_after is None:
            c_after = count_file(work)
        lost = {t: (n, c_after.get(t)) for t, n in c_before.items()
                if t not in ("_migrations",) and (c_after.get(t) or 0) < n}
        grew = {t: (n, c_after.get(t)) for t, n in c_before.items() if (c_after.get(t) or 0) > n}
        log(f"    tables that grew (new rows written by the start): {grew or 'none'}")
        log(f"    _migrations {c_before.get('_migrations')} -> {c_after.get('_migrations')}")
        log(f"    tables that LOST rows: {lost or 'none'}")
        diffs = compare(snap_before, snap_after)
        log(f"    API answers that differ: {len(diffs)}")
        for d in diffs[:25]:
            log("      ", d)
        probs = [p for p in log_problems(text) if norm(p) not in known]
        for p in probs[:15]:
            log("    LOG:", p)
        if lost or diffs or probs:
            ok = False
    log("\nRESULT:", "ok" if ok else "PROBLEMS (see above)")
    sys.exit(0 if ok else 1)


def count_file(work):
    import shutil
    import sqlite3
    src = work / "data/state_machine/db/hiqlite.db"
    snap = work / "count.db"
    for suf in ("", "-wal", "-shm"):
        if Path(str(src) + suf).exists():
            shutil.copy(str(src) + suf, str(snap) + suf)
    c = sqlite3.connect(str(snap))
    names = [r[0] for r in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
    out = {n: c.execute(f'select count(*) from "{n}"').fetchone()[0] for n in names}
    c.close()
    return out


if __name__ == "__main__":
    main()
