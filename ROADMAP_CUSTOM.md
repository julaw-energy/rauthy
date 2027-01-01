# Roadmap of our fork

What is planned for the next releases of `julaw-energy/rauthy` (branch `custom`). Released changes are in
`CHANGELOG_CUSTOM.md`. A pushed tag is never moved: every fix goes out as the next `-custom.N`.

## Next: merge upstream v0.38.5 as `v0.38.5-custom.1` (merged 2026-12-27, not released)

Upstream release: <https://github.com/sebadob/rauthy/releases/tag/v0.38.5>. Only released versions: nothing from
upstream `main` after the tag (acr, the metrics rework, Apple login, remote JWKS) is taken.

**Status 2026-12-27:** merged on branch `upstream-0.38.5` (pushed to `fork`, not merged into `custom`). Unit and
integration tests 686/686 on Hiqlite, `pnpm check` clean, `pnpm test` 19/19, `pnpm build` ok. UI ported: provider
type picker (OIDC, Metadata, Custom, Presets with GitHub and Google), optional userinfo endpoint, device page with
client, device name and user, passkey type select, fixed-height modals. Checked in the browser: provider dialog and
device flow.

- **Check in your apps:** with a granted `resource`, the access token `aud` no longer holds the client id (new
  `client_id` claim). The julaw backend does not send `resource`, so it is not affected.
- **Open:** provider dialog in the light theme and at phone width. Not tested on Postgres.
- **Before release:** rebuild the image, `upgrade_guard_test.py` and `big_data_test.py`, rollback check, then merge
  into `custom`, tag and release.
- **Dev note:** `pnpm build:dropin` and a backend restart refresh the pre-built UI the backend serves (device page,
  `/auth/v1/*` pages); rebuild the wasm modules (`just build-wasm` steps) after a `spow` change, or the proof of work
  fails with an empty `pow`.

## Candidate: UI parity with upstream v0.38.5, in progress (2026-12-27)

Compared page by page with upstream v0.38.5 and brought in line (2026-12-30): Account, Users, Clients, Roles, Groups,
Attributes, Scopes, PAM, Sessions, Events, Blacklist, API Keys, Providers (incl. preset logos), KV, Config (the six
upstream pages; our own settings pages have no upstream), About, and the public pages that need no password
(login form, registration, password reset page and its success message).
Not seen yet (need a login or an emailed link): the login password and MFA steps, the device page, the email-confirm and
revoke pages, the set-password page with a real link, the Privacy revoke dialog (needs a consent of a client without an
MFA requirement) and the unlink provider dialog (needs a real external login).
Also done on the way: confirm dialogs for risky actions (config import, JWK rotation, invalidate all sessions, force
logout, template reset, key migration), per browser tab memory (sidebar section, tabs, table and list state, scroll),
left-aligned user tabs.
Not done on purpose: caching the fetched data (a returning page still refetches), remembering half-typed forms (would
store secrets in the browser), restoring server-paged pages of large Users/Sessions lists.
Done 2026-12-30 and 2026-12-31 (also for the release note): the login form checked after a wrong password (long error
text wraps inside the card), a **Cancel** button on the forgot-password form, **copy settings from an existing client**
when adding one (searchable list; redirect URIs, origins, contacts, SCIM and the secret are not copied, the source's
values are shown as hints in info boxes), more space around popups on phones (1 rem each side), icon-only buttons name
themselves with a tooltip, the invalidate-sessions button shows its icon on every size, page arrows have titles.
Rules for every change: `.claude/skills/frontend-responsive/SKILL.md` (local, not tracked).

Small follow-ups found on the way:
- Replace the JS helper `fitWindow` (inline pixel max-heights) with a CSS layout (`h-dvh`, flex, `min-h-0`) in
  `ListDetails`, the data tables and the account page together. Only worth it if the box jumps on load or the
  mobile address bar misbehaves.
- After a delete in a list, the details sheet closes but `?pid=` / `?uid=` stays in the address bar.
- Hard-coded English → translations: done in five batches via the fork-owned `frontend-next/src/lib/text/` (`tx('key')`,
  English in `en.ts`, 14 languages in `langs/`, fallback English; machine-written, needs native review). Done: list and
  data-table texts (paging, sort, filter, select, bulk delete, CSV, refresh), empty states, all `ConfirmDialog` callers,
  unlink/remove-user/secret/migrate dialogs, Providers/Scopes/Attributes texts, copy-from-client texts, header
  tooltips, "Total", "Saved", and 33 human-language field labels/placeholders (SMTP/channel fields, client
  origins/redirects/lifetimes, reminders, session/user IDs). Still English: filter operator names inside the column filters, Blacklist and SendMail
  texts, technical field labels kept as is on purpose (ID, URI, PKCE, MFA, Client ID, endpoints, Shell, Hostname), toasts other than
  "Saved", "Toggle Sidebar" and other texts in generated `components/ui`. The dictionary now loads only the active language (one small chunk per language, English bundled).
  English only: set `FILTER_LANG_COMMON=en` and `FILTER_LANG_ADMIN=en`; the language picker then disappears and the
  backend ignores the cookie / `Accept-Language` for other languages.
- Masonry for read-only card lists (not for forms: field order matters there).
- Copy from an existing provider when adding one: not done on purpose (the secret cannot be copied and presets cover
  most values). Copy of branding, access rules and required user fields for a client: not done, they use separate
  endpoints.
- Touch screens show no hover tooltip: an icon-only action is only named by its dialog there. A short legend of the
  less common icons (About page or a "?" in the header) was suggested and left out for now.

## Decided: two domains means two Rauthy setups (2026-12-31)

Rauthy has one issuer, one passkey domain (`rp_id`) and one user pool per instance, and no realms. For two domains whose
users must never see each other we run **two separate instances** (own database, branding, mail sender and admins),
routed by hostname. No code change in our fork; real multi-tenancy in one instance is discarded.

## Candidate: version check for our own releases

Not decided. Today the "new version" notice (`src/data/src/entity/app_version.rs`, scheduler in
`src/schedulers/src/app_version.rs`) asks `api.github.com/repos/sebadob/rauthy/releases/latest`, so it tells admins
about upstream releases only, never about ours.

- Ask `julaw-energy/rauthy` instead, or both, and show which one is newer. A config key picks the repository (default:
  ours), so the check can also be switched off or pointed elsewhere.
- **Tag format:** ours are `v0.38.5-custom.1`. `semver` reads that as a pre-release, and the scheduler skips every
  version with a pre-release part, so our tags would never notify. Compare the upstream part first, then the
  `custom.N` counter, and do not treat `-custom.N` as a pre-release.
- **Access:** our repository is public, so `releases/latest` needs no token. Keep the existing 10 second timeout, and
  when GitHub is unreachable or rate limits (60 requests an hour per IP without a token), fail quietly and log it.
- The admin UI shows the notice, the event and the link to the release page; point the link at our release notes.
- Tests: the tag parsing and the "newer than running" rule, with `0.38.4-custom.1`, `0.38.5-custom.1`,
  `0.38.5` upstream, and a real pre-release like `0.39.0-rc.1`.

## Candidate: recovering from a lost passkey

Not decided. Today: register a second passkey, or an admin removes the passkeys and the user sets the account up
again. An e-mail code only works as a fallback once the passkey is removed.

1. Ask users with a single passkey to add a second one; e-mail them when a passkey is added or removed.
2. One-time recovery codes, shown once, stored hashed, only good for enrolling a new passkey.
3. Delayed self-service recovery: verified e-mail and verified phone, a waiting period with alerts on every channel,
   cancelled by any passkey login. Off for admins.

## Released: upgrade to upstream v0.38.0 (Hiqlite 0.17) as `v0.38.0-custom.1` (2026-12-01)

Merged into `custom`, tagged and released after the tests below and a staging run of the release candidates. What is
left is the **production rollout** (step 8): `UPGRADE_BACKUP_DIR` or the S3 bucket, a cold restart, forward-auth
sessions, the IP blacklist, then keep the 0.37 image and the backup for a while. The plan below is kept as it was.


Target: **`v0.38.0-custom.1`**. The counter starts again at 1 with the new upstream version.

Upstream release notes: <https://github.com/sebadob/rauthy/releases/tag/v0.38.0>. Hiqlite release notes:
<https://github.com/sebadob/hiqlite/releases/tag/v0.17.0>.

### Where we start from

- custom.8 already merged upstream `main` at `b76a0728`, 55 commits after 0.37.2. User consent (backend), the LDAP
  server, the forward-auth cookie fix and the first token-exchange fixes are already in our tree.
- **109 upstream commits** are left between `b76a0728` and `v0.38.0`, against our **69 commits** since then.
- A trial merge (2026-12-01) gives **56 files with conflicts**. They are listed below in step 2.

### What makes this upgrade different

- **No way back.** Hiqlite 0.17 writes a new WAL header and a new cache format. The only way back to 0.37 is to
  restore a backup.
- **Only from 0.37, and only from Hiqlite 0.15 or 0.16 that started cleanly.** We are on Hiqlite 0.15.0, so
  production must run a clean start on a 0.37 fork release before it moves to 0.38.
- **Cold restart, never rolling.** Stop every node, update them all, then start them one by one. A new node refuses to
  start while an old node is reachable.
- **Hiqlite throws away its cache on the first start.** The database itself is kept.
- **Upstream has security fixes.** Two of them are high and not described yet. Their merges are `274f31b1` (mailer) and
  `11a1ee00` (device refresh tokens, consents, validation).
- **A forward-auth step.** If forward auth is used anywhere, every session must be invalidated after the upgrade.

### Data checks done so far (2026-12-01)

Unchanged upstream `ghcr.io/sebadob/rauthy:0.38.0` was started on data written by our fork, before any merge work:

- **Chain test** (`tools/upgrade/chain_test.py`): upstream 0.37.2, then custom.10, then upstream 0.38.0, started twice.
  All seeded data is still there.
- **Copy of the dev data** (`tools/upgrade/data_copy_test.py`): custom.10, then 0.38.0, then 0.38.0 again, each
  container in its own network.
  - Every table has the same row count afterwards: 317 events, 16 audit rows, 6 clients and so on.
  - The 4 JWKs still decrypt.
  - Upstream applied its migrations 38 to 40, and our `_fork_migrations` (1 to 15) and fork tables are untouched.
  - Hiqlite dropped the old cache once, as announced ("Dropping the cache data of an older version").

So the storage upgrade and upstream's new migrations work on our data.

- **Our own 0.38 build** (branch `upgrade-0.38`, 2026-12-01): it restored the dev node's real Hiqlite backup
  (`HQL_BACKUP_RESTORE=file:`) into an empty data dir, with its own ports and Hiqlite secrets.
  - All tables kept their row counts. The only changes: `_migrations` 37 to 40, and one expired session cleaned up.
  - The 4 JWKs decrypt, and the service name comes from our DB settings ("Julaw Accounts").
  - The fork migrations are already applied, and the fork cache is cleared on the build change.
  - The second start replays its committed logs and runs cleanly.
  - This is also the production path: **a 0.37 backup restores into 0.38.**
- **Big database, custom.10 to our 0.38 build** (`tools/upgrade/big_data_test.py`, 2026-12-01, test image
  `rauthy-custom:0.38-migtest` from `5d612eeb`, release profile). Production runs custom.10 on Hiqlite, single node,
  so this is its exact path.
  - custom.10 was filled through its API (5,000 users with values, typed attributes and passwords, 150 clients with
    access rules, required data, themes and SCIM, 12 providers, 1,200 logins), then every table was copied 4 more
    times through Raft, and the tables only a session can write got rows in the format the code reads. In all:
    **933,261 rows in 66 of 67 tables, 187 MB.** Only `settings` stayed empty.
  - 0.38 started twice on it, healthy after 2 s each time. Hiqlite dropped the old cache as announced.
  - **No table lost a row.** `_migrations` 37 to 40, `audit_log` +2 and +3 (startup entries).
  - The admin answers of custom.10 and 0.38 are the same: groups, roles, scopes, clients, typed attributes,
    providers, API keys, PAM, a sample of users with their attributes and clients with their access rules and
    required data, and the paged user and session lists. No new error in the log.
  - **The one difference: the IP blacklist is empty afterwards** (60 entries before). It lives only in Hiqlite's
    cache, which 0.17 drops on the first start. Write down active bans before the upgrade and add them again after.
- **Still to check:** a copy of the production data, with the real `config.toml`.
- **A hand-made copy of the SQLite file is not a backup.** Restoring one made openraft panic ("vote must be greater
  than the leader id of last_log_id"), and the process kept running without serving. Only restore files that Hiqlite
  wrote itself (`state_machine/backups/backup_node_*.sqlite`, or S3).

**Found on the way:**

- **custom.4 straight to custom.8 logs a cache error.** custom.8 cannot read a `Client` that custom.4 left in the
  Hiqlite cache (`Bincode: invalid length 26, expected struct Client with 27 elements`), so the anti-lockout check fails
  on that start. A chain through custom.6 and custom.7 does not show it. Check which version production runs: if it is
  custom.4 or older, test that exact jump to custom.10 or 11 before step 0. If needed, clear the cache once on the first
  start.
- **A copy of the data must run on an isolated network.** The data keeps the node addresses it was written with. On
  the host network, a container on copied dev data connected to the running dev node, because both use the same
  secret. Nothing was changed there, but a production rehearsal on the host network could reach live nodes.
  `data_copy_test.py` therefore runs each container in its own network.

### Step 0: before we touch code

- [ ] **Decide about `0.37.2-custom.11`.** The (i) tooltip fix (`11b38b39`) and the book update (`3a87ab49`) can wait
      for `0.38.0-custom.1`. Release custom.11 only if production should get a last 0.37 release first.
- [x] **Bring production to the latest 0.37 fork release** and let it start cleanly once. That covers the Hiqlite
      0.15/0.16 requirement. Production runs custom.10 on Hiqlite, single node (confirmed by the maintainer,
      2026-12-01).
- [ ] **Note the active IP blacklist entries** before the upgrade: 0.38 starts with an empty blacklist.
- [ ] **Check the production config against the new startup checks.** v0.38 refuses to start on any of these:
  - an SMTP URL without `smtp_username` or `smtp_password`, or a `root_ca` that holds no valid PEM certificate
  - `MIGRATE_DB_FROM` set together with more than one node in `HQL_NODES`
  - `pow.difficulty` outside `10..=99`
  - an invalid `jwk_autorotate_cron` or `maxmind_update_cron`
  - a `pub_url` that is not a valid certificate name
  - the old `learner_only` key in the Hiqlite config. It is now a marker on the node line.
- [ ] **Check everything that calls the Hiqlite API** (scripts, the dashboard, monitoring). The secret now goes in
      `Authorization: Bearer <secret>`, not in `X-API-SECRET`.

### Step 1: merge on its own branch

- [ ] Branch `upgrade-0.38` from `custom` and merge tag `v0.38.0` with `/sync-upstream`. Do not merge `main`.
      `custom` stays releasable for 0.37 fixes until the upgrade is done.
- [ ] Update `Cargo.toml` to `version = "0.38.0"` and Hiqlite `0.17.0`.
  - Keep the `s3` feature if we push backups to a bucket. `backup` no longer pulls in S3.
  - Pick exactly one rustls backend. `aws_lc_rs` is the default.
- [ ] **`Dockerfile.fork`:** OpenSSL is gone, and RSA and rustls now use `aws-lc-rs`. Check the builder packages
      (`clang`, `build-essential`, and maybe `cmake` for `aws-lc-sys`). Update the builder tag from upstream's
      `justfile`.

### Step 2: resolve the 56 conflicts

**Mechanical. Take both sides:**

- `Cargo.lock`: regenerate it.
- `justfile`
- `book/book.toml`: upstream moved to mdbook 0.5. Check that our book pages still build.
- `book/src/swagger.md`: we deleted it and upstream changed it. Keep it deleted.
- `book/src/auth_providers/index.md`, `book/src/work/custom_scopes_attributes.md`
- The admin i18n files (12), `common/en.ts` and `Documentation.svelte` in `frontend/`
- `src/api/src/openapi.rs`, `src/bin/src/server.rs`: the route lists.
- `src/data/src/entity/mod.rs`, `src/data/src/lib.rs`, `src/middlewares/Cargo.toml`

**Behaviour on both sides. Decide each one and add a test:**

| Files | Upstream | Ours | Keep |
|---|---|---|---|
| `email/mailer.rs`, `rauthy_config.rs` | SMTP checked at startup. **Security:** the recipient is built with `Mailbox::new`, not by formatting the name into a string | the mailer rewrite: SMTP settings live in the DB, the start is never blocked, channels | ours, plus upstream's `recipient()` builder. Our `format!("{} <{}>")` does not panic, but a name like "Doe, John" makes the mail fail. Run the startup check only on values from the file |
| `api/fed_cm.rs`, `service/oidc/authorize.rs`, `oidc/validation.rs`, `oidc/mod.rs` | consent on the login page and for FedCM, MFA method selection, the passkey `FirstFactor` fix | FedCM gate (group, MFA, required data, access rules, nonce, exact origin), group check before MFA | both: our checks plus upstream's consent grant. Re-run `zzp_fed_cm_gate` and `zzq_fed_cm_attacks` |
| `entity/auth_providers.rs`, `api_types/auth_providers.rs` | claim mappings to roles and groups, `hide_login`, a new JSONPath matcher | `trust_mfa`, provider pictures, user values from claims | both. Check that a mapped role or group does not fight our `PUT`/`DELETE /users/{id}/groups/{group}` |
| `entity/users.rs`, `users_values.rs`, `user_values_validator.rs`, `api/users.rs`, `api_types/users.rs` | users can clear their required values, the profile-wipe fix on password change, concurrent-save fixes, name search | gender, typed and verified attributes, `keep_hidden`, the required-data split, E.164 phone | both. Upstream's "clear required values" must respect our per-client required data |
| `oidc/userinfo.rs`, `token_set.rs`, `jwt/claims.rs` | `preferred_username` fallback, `at_hash` alg fix | real `phone_number_verified`, the new address format, `UserClient::touch` | both |
| `migration/db_migrate.rs`, `inserts.rs` | new columns (client consent, `actor_same_client`, claim mappings) | our tables in both migration directions | both. Test Hiqlite to Postgres and back with all our tables |
| `api/events.rs` | refactors | the read marker | ours on top of upstream |
| `entity/email_jobs.rs` | the "Send" button fix | multi-recipient jobs and channels | ours, plus check upstream's fix |
| `entity/pictures.rs`, new `data/shutdown.rs` | storage shutdown through a global handler on fatal errors | S3 down at boot no longer stops the start | ours. A fatal error must not come back for an unreachable bucket |
| `html/mod.rs`, `html/templates.rs`, `api/html.rs` | new pages | our Config pages | both |
| `entity/user_attr.rs`, `entity/atproto.rs`, `schedulers/user_login_states.rs` | refactors and the cache-race fixes | typed attributes, reminders | both |

**After the merge:**

- [x] **Use the new cache pattern in our own entities.** Done for `client_access_rules` and `client_required_fields`,
      the caches filled from a DB read. Upstream fixed cache invalidation races (#1931) with
      `DB::cache_delete_delayed(..)` instead of `hql().delete()` / `clear_cache()`. Apply it to our 39 new `.rs` files
      where they invalidate caches: `client_access_rules`, `client_required_fields`, `settings`, `user_clients` and
      the others.
- [ ] **`db_version.rs`:** the guard panics unless the version is `0.37`. Take upstream's version and keep our fork
      migrations working: `adopt_before_upstream()`, and the `_fork_migrations` table after upstream's migrations
      38 to 40 and V33 to V35.
- [ ] **Check our short-cookie fix** (custom.10: a 6-byte length check before decrypting) against upstream's code. Keep
      it unless upstream fixed the same thing.

### Step 3: tests in the new layout

- [x] Upstream moved its integration tests into `src/bin/tests/integration/` and runs them with `cargo nextest`
      (#1967, #2002). Our tests still sit in the old flat layout and will not build there: `zza_` to `zzq_`,
      `fed_cm_common`, and our changes in `handler_*`. Move them into the new layout.
- [ ] `cargo fmt` with upstream's extended `rustfmt.toml`, clippy with upstream's new lints, and the unit tests.

### Step 4: port the new upstream UI to `frontend-next`

The image ships `frontend-next` only. Done on `upgrade-0.38` (2026-12-01), each one being upstream's v0.38.0 script
with our additions on top and shadcn markup:

- [x] **Login page:** keep-alive and a restart when the session has expired, the MFA method choice (`MfaSelection`),
      the consent block (`LoginConsent`), "Password forgotten" always shown, providers with `hide_login` hidden, and
      the 1024-character password limit. Without it every MFA login fails on 0.38: the login answer is now a list.
- [x] **Provider callback:** the MFA choice, and a lost consent goes back to the login page.
- [x] **Registration:** the password at registration (`danger_reg_acc_init_immediate`) and the consent before a
      provider registration.
- [x] **"Open the App to continue"** after a passkey, for native apps.
- [x] **Account page:**
  - A password change sends the profile along with it. Without that, a password change would clear the profile or
    be refused on 0.38.
  - The email field is locked with `self_service_email_change_deny`.
  - A consent revoke warns that all sessions end.
- [x] **Admin pages:**
  - Provider claim mappings editor and the `hide_login` switch.
  - The Users tab on groups and roles. A group is removed through our compare-and-swap endpoint.
  - User search by name and username.
  - Group admins see the connected apps and consents of the users they manage.
  - The client's consent source and `actor_same_client`. A save from the UI no longer resets them.
  - The instance label.
- [x] **Checked in a browser** (2026-12-01, isolated 0.38 test server):
  - login with consent: the details, the required box, the password step
  - connected apps, and a consent revoke that logs out and asks for consent again
  - user search by name
  - group users and removing a user from a group
  - provider "Hide Login Button" and a claim mapping, saved and still there after a reload
  - the hidden provider is not shown on the registration page
  - the client's consent source
- [ ] **Not checked in a browser:** the MFA method choice, which needs a user with a passkey and an email OTP, and the
      "Open the App" link, which needs a native-app client.
- [ ] **Later, refinements from upstream's UI refresh (#1936):**
  - The unsaved-changes guard.
  - ToS transition and blacklist expiry entered in local time instead of UTC.
  - The event level filter.
  - Deep links to user tabs (`userTab`).

### Step 5: config of our deployments

- [ ] **Hiqlite:**
  - `wal_size` (now 8 MiB) and `logs_until_snapshot` (now 100k). Keep the defaults unless disk is tight.
  - `secret_metrics`, for `/metrics` and `/backup` monitoring.
  - `backup_file_prefix`, if the backup bucket is shared with another app such as the lab MinIO.
  - `shutdown_delay`: at least the readiness interval + 1 s, and the delay + 10.5 s must stay below the orchestrator's
    grace period.
  - `slow_query_threshold`, `saturated_pool_threshold`, `log_slow_queries`
- [ ] **Rauthy:**
  - `[consent]`: off until step 4 is done.
  - `cred_stuff_detection.enable`: set it to false if users share one NAT IP.
  - `user_registration.reserved_names`: the default list now blocks `admin`, `support` and others for open
    registration and email changes.
  - `reject_plus_subaddressing`, `post_reset_redirect_uri`, `password_reset_redirect_timeout`, `logging.log_file`
- [ ] Add every new key to `config.toml` and to the deployment env with a decision, not just the defaults.

### Step 6: verify

- [ ] Run the full suite on Hiqlite and on Postgres (Postgres needs `postgres18` stopped, see CLAUDE.local.md).
- [ ] Run the image suite against the built image (UA proxy, bootstrap mount).
- [ ] **Upgrade chain** (`tools/upgrade/chain_test.py`, Hiqlite and `--db postgres`):
  - upstream 0.37.2, then custom.4/.6/.7/.8/.10, then the 0.38 candidate, started twice
  - check the fork migrations, the cache wipe on the first start, and that all data is still there
- [ ] **Rehearse on a copy of the real production data** with the real `config.toml`. Then try to start the old image on
      it, and expect it to refuse: that is the "no downgrade" check.
- [ ] If production is HA: rehearse the cold restart with a node set to the old version, and check the "old node
      reachable" guard.
- [ ] Check the new UI pieces in a browser (consent, MFA selection, claim mappings, keep-alive), in light and dark
      mode and at phone width.
- [ ] Re-run the FedCM tests and the `tools/signin-lab` checks.

### Step 6b: upgrade guard (done 2026-12-01)

- [x] `src/data/src/upgrade_guard.rs`: before Hiqlite opens the data dir, data of an older minor version needs
      `UPGRADE_BACKUP_DIR` (copy of the whole data dir, checked, `RESTORE.txt`) or `UPGRADE_WITHOUT_BACKUP=true`,
      otherwise the start is refused with nothing changed. Logs every step with `Upgrade guard:`.
- [x] Tested with `tools/upgrade/upgrade_guard_test.py`, including the rollback to custom.10 (see the book page).
- [x] S3 path (2026-12-01): without `UPGRADE_BACKUP_DIR`, but with Hiqlite's S3 backups configured, a checked
      pre-upgrade backup goes into that bucket (`backup_node-pre-upgrade-<version>_<node>_<ts>.sqlite`, never cleaned
      up automatically). Tested with `tools/upgrade/s3_guard_test.py`, including the restore from S3 by custom.10.
- [ ] **Production:** 0.38 does not start while the backup bucket is unreachable (Hiqlite 0.17 tests it at startup).
      Check the bucket answers before the upgrade.
- [x] Docs: book *Upgrading a Hiqlite Instance* (0.38 part), *Building and Releasing This Fork*, README fork note,
      `tools/upgrade/README.md`, `CHANGELOG_CUSTOM.md`.

### Step 7: release `v0.38.0-custom.1`

- [ ] Write a `CHANGELOG_CUSTOM.md` section. Put upstream's operator steps under **Breaking**: backup, cold restart,
      no rollback, invalidate sessions if forward auth is used, the new startup checks. Add our merge decisions and
      the (i) fix.
- [ ] Merge `upgrade-0.38` into `custom`.
- [ ] Tag, build the image, `imgsync push`, push to ghcr, create the GitHub Release.

### Step 8: production

- [ ] **Back up first:** mount a backup volume and set `UPGRADE_BACKUP_DIR`. The upgrade guard copies the whole data
      dir before Hiqlite opens it and writes `RESTORE.txt`; without a setting 0.38 refuses to start. Add a volume
      snapshot if you can. Keep the 0.37 image and the backup until 0.38 has run for a while.
- [ ] **Staging first:** `rauthy-custom:0.38.0-custom.1-rc.3` via `imgsync pull`, on a copy of the production data.
- [ ] Stop **all** nodes, update them, then start them one by one.
- [ ] If forward auth is used: invalidate all sessions (Admin UI, Sessions).
- [ ] Watch the logs for slow-query and saturated-pool warnings, and the cache rebuild.

## Later

- **Check the "Trust MFA of this provider" checkbox** in the new UI. It was not found in the provider dialog, although the
  changelog says it exists.
- **Book:** the screenshots still from the old UI (`api_key_2`, `api_key_test`, `api_key_permission`,
  `4_rauthy_github_login`, `1_github_app_create`), a page for the Config pages (New users, Static settings), and the cache
  clear on a build change.
- **Check the PAM page:** placement of the "Add" button after the table toolbar change.
- **Production rollout** of the custom releases (see the rollout notes in the maintainer's memory). Needed before the
  0.38 upgrade, see step 0.
- **FedCM / silent sign-in:** stays experimental, not used by our apps for now. Look again when the spec and the browsers
  settle.
- **Clean up dev leftovers:** `signin-lab`, the Traefik routes `accounts-dev-lab-authorize` and `accounts-dev-fedcm-apex`,
  the `signin_lab` and `pkce_test_app` clients.

## Security hardening and metrics (from the 2026-12 research on Keycloak, Authelia, Okta, authentik)

Ranked. Build on the upstream metrics registry once we have merged it (see the upstream merge notes).

1. **Alerts on events we already count:** NewRauthyAdmin, UserPasswordReset bursts, JwksRotated, ForcedLogout, SecretsMigrated.
2. **Failure reason on failed logins:** unknown user, bad password, MFA failed, account disabled.
3. **MFA failure counter by type** (TOTP, passkey).
4. **Per-IP throttle for wrong API keys** (today nothing blocks it; the failed-login counter can be reused).
5. **Password spraying detection:** many users from one IP, or one user from many IPs.
6. **Refresh token reuse detection** with a metric (check first whether upstream has it).
7. **Token issuance counters** by grant type and client (upstream has `tokens_issued` by grant type).
8. **Gauges:** sessions per user, days until the signing keys or backups are stale.
9. **Bind `/metrics` to localhost by default** (obsolete with the upstream bearer-token endpoint).
10. **Password breach check** (HIBP-style, k-anonymity).
11. **Grafana dashboard** shipped next to `tools/metrics/rauthy-alerts.yml`.
