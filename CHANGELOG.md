# Changelog

## [26.12.14] - 2026-12-31

- Version aligned across all ifdd-de repositories (26.12.14).
- Keycloak 26.8.4 (before 26.8.2), with the fixes of 26.8.3 and 26.8.4, among
  them CVE-2026-127227: with an external identity provider one account could
  take over another. `realm/ifdd_realm/builtin/keycloak-26.8.4.json` is a
  partial export of a fresh realm of that version; its scopes are those of
  26.8.2.
- CI: apt no longer reads the Microsoft packages of the runner image, which
  sometimes answer 403; downloads are tried again.

## [26.12.13] - 2026-12-31

- Version aligned across all ifdd-de repositories (26.12.13).
- New client roles of the backend client: `ifdd_be_role_nodes_erase` (default
  `ifdd_nodes_erase`) and `ifdd_be_role_names_read` (default `ifdd_names_ro`),
  the roles ifdd-be checks for `DELETE /{segment}/{id}/versions` and
  `POST /names`. Nobody has them by default. Upgrade: create them by hand in a
  realm that is already imported.
- The account console (`/realms/<realm>/account`) works: the realm file describes
  the clients `account` and `account-console` with their scopes and roles.
  Before, Keycloak created both during the import without any client scope, and
  the console answered every user with 403. Upgrade: the file takes effect only
  when Keycloak creates the realm. In a running realm assign the default client
  scopes `acr`, `basic`, `email`, `profile`, `roles` and `web-origins` to the
  client `account-console` in the admin console.
- A port in `ifdd_oidc_realm` (e.g. `https://id.dev.example.test:2443/realms/ifdd`)
  works behind the proxy: the router rule uses the host without the port
  (`IFDD_KEYCLOAK_ROUTER_HOST` in `.env`, written only then). Before, the rule
  was ``Host(`<host>:<port>`)``, which matches no request, although the hook
  accepts a port. Instances without a port render as before, except for the
  fallback in the router rule.
- The backup waits for the database before its dump on start. After a restart of
  the host Docker starts all containers at once; the dump could fail and the
  service stayed unhealthy until the next scheduled run.

## [26.12.12] - 2026-12-13

- Version aligned across all ifdd-de repositories (26.12.12).

## [26.12.11] - 2026-12-11

- Version aligned across all ifdd-de repositories (26.12.11).
- Context groups are named `ctx_<pattern>` (before `ifdd_ctx_<pattern>`), the
  root group `ctx_<ifdd_context_root>`. The prefix was the only name fixed to
  `ifdd`; `ctx_` fits any naming of the other roles and groups. Upgrade: a
  realm that is already imported keeps its `ifdd_ctx_*` groups; new realms and
  `ifdd-meta keycloak add-context-group` use `ctx_`. Rename the groups in the
  admin console or keep both, the client roles grant the rights.
- New test `test_no_name_is_fixed_to_ifdd`: with every name variable renamed,
  no role, group, client or scope keeps `ifdd`.
- The signed-in role and the write role of the nodes come from the variables
  that ifdd-be checks: `ifdd_be_role_public` and `ifdd_be_role_nodes_write`
  replace `ifdd_keycloak_role_public` and `ifdd_keycloak_role_nodes_write`.
  Before, the two pairs could differ, and ifdd-be then answered 403 to every
  user (`/prot_version`, writes). `ifdd_be_role_nodes_read` was shared before.
  Upgrade: a `cruft update` gives the new variables their default
  (`ifdd_public`, `ifdd_nodes_rw`); pass your values with
  `--variables-to-update` (ifdd-meta does that) if they differ. A realm that is
  already imported does not change.
- README, realm and setup pages and the comments of the realm generator name
  `ifdd-meta keycloak add-context-group` for further context patterns instead
  of the old `keycloak_add_context_role.py`, which no longer exists.

## [26.11.11] - 2026-11-24

- Version aligned across all ifdd-de repositories (26.11.11).
- Keycloak 26.8.1 -> 26.8.2 (`ifdd_keycloak_image`; security fixes, among
  them CVE-2026-19688). New built-in scopes file
  `realm/ifdd_realm/builtin/keycloak-26.8.2.json`, a partial export of a fresh
  realm of the 26.8.2 distribution: the scopes of 26.8.1 plus the new
  `kc-admin-api`.
- From 26.8.2 on the admin API accepts only tokens with the scope
  `kc-admin-api` (its audience). The client of the user scripts
  (`ifdd_keycloak_useradmin_client_id`) gets it as a default scope whenever
  the Keycloak version has it; without it its tokens get 401. Documentation:
  how to add the scope to that client in a realm imported before.

## [26.11.3] - 2026-11-21

- CI: GitHub Actions pinned to commit SHAs (version as comment),
  `persist-credentials: false` on every checkout, top-level read-only
  `permissions` where they were missing; the same in the workflows of the
  instance (there also raised to the actions' current major versions).
- `ifdd_keycloak_lab_client_id` may be empty for an installation without
  ifdd-lab: then the realm has no lab client and no lab groups, `.env` and the
  compose files carry no lab secret, the realm page has no lab sections, and
  the realm keeps idle SSO sessions for 30 min as before (8 h only with the
  lab client). New fixture `no-lab`; the realm of every other fixture is
  unchanged.
- Client `ifdd_keycloak_lab_client_id` (default `ifdd-lab`) for the
  JupyterHub of `ifdd-de/lab`: confidential, code flow with PKCE S256,
  redirect `https://<ifdd_lab_host>/hub/oauth_callback`, the audience of
  ifdd-be and the group claim. Full scope: its tokens carry every role of the
  user, also context patterns created later, because notebooks act with the
  rights of the person logged in. Secret `IFDD_KEYCLOAK_LAB_CLIENT_SECRET`
  (also per further realm).
- Groups `ifdd_keycloak_lab_users_group` and `ifdd_keycloak_lab_admins_group`
  (membership only, claim `groups`).
- Sessions: the realm keeps idle SSO sessions for 8 h (before: 30 min);
  every client of the template except the lab client keeps 30 min with
  `client.session.idle.timeout`, the lab client gets 8 h idle and 24 h at
  most. Keycloak 26.8.1 refuses a client value above the realm's, and a realm
  file with 30 min in the realm and 8 h in a client fails to import. Keycloak's
  built-in clients (account console) follow the realm.
- `realm/OVERVIEW.md` shows the session idle time of every client.
- Values files without `[clients.lab]` still load (no lab client, no lab
  groups).
- Realm page (en, de): groups, client, sessions, and how to add the client to
  an existing realm with `kcadm.sh` (tested against Keycloak 26.8.1).

## [26.11.2] - 2026-11-18

- `ifdd_keycloak_proxy_gate_hosts` may be empty: no host behind the login
  gate, for an installation without wf. The client of oauth2-proxy then has
  no redirect URIs and no post-logout redirect URIs; its secret stays. The
  variable is shared with `ifdd-de/proxy`, whose default is empty, and the
  hook of 26.11.1 refused that value. Found by the integration run of
  `ifdd-de/meta`. The default here stays `ifdd_wf_host`.
- Realm page (en, de) and README: what an empty value means.
- Test for an empty value; it fails with the template of 26.11.1.

## [26.11.1] - 2026-11-14

- Further realms take client secrets of their own,
  `IFDD_KEYCLOAK_<CLIENT>_CLIENT_SECRET_<SUFFIX>` (realm name in capitals,
  `_` for other characters than letters and digits). Before, every realm of
  the Keycloak shared the secrets of the instance's realm. New variable
  `ifdd_keycloak_extra_realms` (default empty) lists the realms; the hook
  generates their secrets into `.env`, the compose files pass them, and
  `realm/build_realm.py` refuses a further realm whose secrets they do not
  pass. The pre-generation hook rejects the own realm, `master`, invalid and
  clashing names.
- Realm page: section on the secrets of further realms; setup page: section
  on several servers; troubleshooting rows for both messages.
- Fixture `multi-server` (three further realms); tests for the secrets per
  realm, checked against the Keycloak 26.8.1 distribution.
- Upgrade: an instance with further values files must list their realms,
  `cruft update --variables-to-update '{"ifdd_keycloak_extra_realms": "<realms>"}'`,
  and add their variables to `.env` by hand (see the realm page). Realms that
  exist already keep the secrets they were imported with; rebuilding their
  import files only matters for a new import.
- Documentation: the architecture diagram in `docs/en` and `docs/de` is
  PlantUML instead of Mermaid, so it also renders in PDF builds. The Sphinx
  project of the full documentation needs `sphinxcontrib-plantuml`, Java and
  Graphviz instead of `sphinxcontrib-mermaid`. `tests/docs/get_plantuml.sh`
  downloads the pinned PlantUML jar (1.2026.10) for `tests/check_docs.py`; the
  template CI installs Java and Graphviz.

## [26.10.3] - 2026-10-30

- Keycloak 26.8.1 (`ifdd_keycloak_image`, was 26.8.0) with the built-in
  client scopes of that version (`realm/ifdd_realm/builtin/keycloak-26.8.1.json`,
  partial export of a fresh realm; the same scopes as 26.8.0). The file of
  26.8.0 stays for instances on that image.
- Documentation check: Sphinx 9.2.0 (`tests/docs/requirements.txt`).
- Upgrade of an existing instance to Keycloak 26.8.1: `cruft update
  --variables-to-update '{"ifdd_keycloak_image":
  "quay.io/keycloak/keycloak:26.8.1"}'`, then
  `docker compose -f docker-compose-production.yml up -d`; the realm is not
  touched.

- Backup of the database: a service `backup` in the production compose file
  (image `prodrigestivill/postgres-backup-local`) runs `pg_dump` on a schedule
  and on every start, and keeps daily, weekly and monthly dumps in `backups/`
  of the instance, a bind mount, not a volume. Its health check (503 after a
  failed dump) probes every 5 s in the first two minutes, so `up --wait` of
  the meta repository does not time out; the image's own check would wait
  5 minutes. New variables
  `ifdd_keycloak_backup_image` (default
  `prodrigestivill/postgres-backup-local:18`, same major version as
  `ifdd_keycloak_postgres_image`, checked by the pre-generation hook),
  `ifdd_keycloak_backup_schedule` (`@daily`), `ifdd_keycloak_backup_timezone`
  (`UTC`), `ifdd_keycloak_backup_keep_days`, `_keep_weeks`, `_keep_months`
  (`7`, `4`, `6`).
- The backup service runs as the host user of the new `.env` entries
  `IFDD_KEYCLOAK_BACKUP_UID` and `IFDD_KEYCLOAK_BACKUP_GID`. The
  post-generation hook writes the ids of the user who generates the instance
  (new placeholders `<<host:uid>>`, `<<host:gid>>`), refuses to run as root,
  and creates `backups/` with mode 0700. `backups/` is in the instance's
  `.gitignore`.
- `adm_backup_restore.sh DUMP_FILE` restores a dump: confirmation, safety dump
  of the current database in `backups/pre-restore/`, new database, Keycloak
  stays stopped if loading fails.
- Documentation: backup and restore in `operations`, new section in
  `troubleshooting`, entries in `setup`, `security`, `reference`, `index` and
  `build-release`. The former note that a restore needs the database password
  of the old `.env` was wrong: a dump of one database holds no roles or
  passwords.
- Instance CI: the compose check replaces the new placeholders and creates an
  empty `backups/`.
- READMEs: a section on the use of large language models; the READMEs no
  longer carry test reports.
- Upgrade: `cruft update` leaves `.env` alone and Git keeps no empty
  directory. Before the next `docker compose up` add
  `IFDD_KEYCLOAK_BACKUP_UID` and `IFDD_KEYCLOAK_BACKUP_GID` (values of `id -u`
  and `id -g`) to `.env`, and run `mkdir -m 700 backups`.
- Time series API (ifdd-ts-api): new client `ifdd_ts_api_oidc_client_id`
  (default `ifdd-ts-api`) that only carries roles and is the audience of the
  tokens of ifdd-ts-api: `ifdd_ts_api_role_read` (`ifdd_ts_ro`),
  `ifdd_ts_api_role_write` (`ifdd_ts_rw`) and the context root as store
  pattern. New client `ifdd_keycloak_ts_ingest_client_id` (`ifdd-ts-ingest`)
  with client credentials, write role and root. The service accounts of ct
  (write, root) and of the api client (read, root) get roles of ifdd-ts-api
  too; ct also in its scope mapping. Values files without `[clients.ts_api]`
  still load and give a realm without these clients.
- New `.env` entries `IFDD_KEYCLOAK_TSAPI_CLIENT_SECRET` (required by
  Keycloak for the client, used by nobody) and
  `IFDD_KEYCLOAK_TSINGEST_CLIENT_SECRET`; the compose files require both. The
  pre-generation hook checks the new names (roles without a dot, distinct).
- Documentation: `realm` (clients, section "Time series API", adding the
  clients to an existing realm with `kcadm.sh`), `reference`, `setup`.
- Upgrade of a running realm: see `realm`, "Adding the clients of ts-api";
  it prints the two secrets for `.env`.

## [26.10.2] - 2026-10-14

- `realm/OVERVIEW.md` is a Sphinx page: it starts with the MyST label
  `ifdd-keycloak-realm-overview`. The page `realm` of the documentation says
  how to put it into the full documentation. Template CI builds it with
  `sphinx -W` for every fixture.
- Description of the realm role `ifdd_public`: names `/prot_version` (the
  endpoint ifdd-be has), not `/version_protected`. Existing realms keep the
  old text until it is changed in the admin console; Keycloak imports the
  file on the first start only.
- Documentation of the instance in `docs/en` and `docs/de` (Sphinx sources,
  MyST Markdown): index, setup, build and release, operations, security,
  troubleshooting, reference, realm. The instance README is now an entry
  point with a quick start, the links and the license; its
  former sections moved into the documentation (the steps for existing
  realms into the page `realm`).
- `docs/_build/` in `.gitignore` of the instance.
- Template CI: `tests/check_docs.py` checks for every fixture that both
  languages match and build without warnings (`tests/docs/conf.py`,
  `tests/docs/requirements.txt`).

- Backend client: the redirect URI of the backend is exactly
  `<ifdd_be_url>/docs/oauth2-redirect` (Swagger UI of ifdd-be-core) instead
  of the pattern `<ifdd_be_url>/*` (RFC 9700, 2.1). New test: no redirect
  pattern in the backend client. Golden files regenerated. Existing realms:
  see the instance README, "Restricting the backend redirect in an existing
  realm".

- Context patterns (ifdd-be-core "Contexts and access"): new shared variable
  `ifdd_context_root` (default `ifdd.de`). The backend client gets a client
  role of that name (no realm role), a group `ifdd_ctx_<root>` grants it,
  and the service accounts of api, ct and ts hold it (ct and ts also in
  their scope mapping). The pre-hook requires a dotted lower-case name.
  Existing realms: see the instance README, "Adding the context root to an
  existing realm".

- Backend client: its own client roles also in the ID token and the userinfo
  response, for ifdd-ui (`user.profile`); the access token is unchanged.
- New client `ifdd_keycloak_useradmin_client_id` (default `ifdd-user-admin`):
  client credentials only, for scripts that create users, set their
  passwords and add them to groups (`keycloak_add_user.py`). Its service
  account has `manage-users` of `realm-management` and nothing else; full
  scope off. `.env` gets `IFDD_KEYCLOAK_USERADMIN_CLIENT_ID` and
  `IFDD_KEYCLOAK_USERADMIN_CLIENT_SECRET`.
- Upgrade: the compose files now require
  `IFDD_KEYCLOAK_USERADMIN_CLIENT_SECRET`, and `cruft update` leaves `.env`
  alone. Before the next `docker compose up`, add the client to the running
  realm and both lines to `.env` (instance README, "Adding the user admin
  client to an existing realm").

## [26.10.1]

Review of 2026-10-03 (RFC 9700), checked against Keycloak 26.8.0:

- Backend client: PKCE S256 required, implicit flow off, exact UI redirect
  URIs (`/authentication/callback`, `/authentication/silent-callback`).
- Script client: client credentials only.
- No client offers `offline_access`; the backend audience scope is no longer
  a realm default; ifdd-ts and ifdd-ct without full scope.
- Node roles also as client roles of the backend client; new role
  `ifdd_nodes_priv`; groups `ifdd_nodes_readers`, `ifdd_nodes_writers`,
  `ifdd_nodes_privileged`; the default role only grants `ifdd_public`.
- Refresh token rotation, brute force protection, password policy, login
  and admin events.
- Health check of the Keycloak container (readiness incl. database).

### Initial

First release of `ifdd-de/keycloak`.

- Keycloak 26.8.0 with PostgreSQL 18 in one compose project, behind an
  `ifdd-de/proxy` instance; realm created once by the start import
  (`--import-realm`), the database is authoritative afterwards.
- Realm derived from a Keycloak 26.5.0 export: only what differs from a fresh
  realm is kept; the built-in client scopes are those of a fresh 26.8.0
  realm. `d5_*` names became `ifdd_*`; the custom login theme was dropped;
  the authorization services of the script client (a js policy that 26.8
  can no longer import) were switched off.
- Clients for the other services: ifdd-ct (client credentials, write role),
  ifdd-ts (Grafana login and client credentials, roles admin, readwrite,
  readonly), ifdd-proxy (oauth2-proxy, group claim, group `ifdd_wf_admins`).
- Secrets generated into `.env` by the post-generation hook and handed to
  the realm import as environment variables.
- The realm import file is generated by `realm/build_realm.py` from
  `realm/values.toml` (written by cruft); roles, groups, scopes, clients and
  service accounts are modelled in separate modules, built-in scopes come
  from a data file per Keycloak version. The file is committed and checked
  by the instance CI, together with `realm/OVERVIEW.md`, a generated
  overview of the realm as Markdown tables.
- `ifdd_public` (signed in, no further rights) is in the default role and
  reaches the tokens of the backend client; redundant session note mappers
  removed; oauth2-proxy redirect URIs from `ifdd_keycloak_proxy_gate_hosts`.
