# Qt staging inventory — local review only

Review date: 2026-10-30. Branch: `feature/v1.1.0`. No server was contacted and
no Discord, game, service or production configuration was changed. A local
template is evidence of source availability, not evidence of deployment.

| Component | Locally established | Still required / unverified |
| --- | --- | --- |
| Isolated receiver and database | `receiver/oauth_receiver.py`, `tools/init_pilot_db.py` and `deploy/pilot/wlt-oauth-receiver.service` provide the OAuth receiver, new-only pilot DB initializer and unit template. The older `deploy/staging/wow-tracker-staging.service` instead starts `receiver.isolated_receiver` with a shared-token contract; it cannot serve the Qt OAuth handoff. | A separately approved staging instance, dedicated unprivileged account, disposable initialized DB, rollback/backup and verified running service. No host status was checked. |
| HTTPS/TLS | `docs/SERVER-INSTALL.md` describes loopback OAuth receiver plus private Tailscale Serve HTTPS. `receiver.oauth_receiver.Config` requires a matching HTTPS origin and `/oauth/callback` outside explicit loopback tests. | Approved distinct staging hostname/origin, certificate, Serve route, tailnet ACL and Windows/browser access. No route, certificate or DNS was verified. |
| Discord OAuth | Provider, PKCE, handoff, membership checks and one-user pilot allowlist exist in source and synthetic tests. | Separate staging Discord application, registered exact callback, server-side client secret and membership bot credential, configured test guild and one allowed test user ID. The repository proves none of these are provisioned. |
| OAuth secret delivery | `receiver.oauth_receiver.main()` reads `oauth-client-secret` and `membership-bot-token` via `CREDENTIALS_DIRECTORY`. | The pilot service template has no `LoadCredential=` directives, while `docs/SERVER-INSTALL.md` still describes env-file secrets. Review and align the service/secret-delivery plan before any deployment. Do not place secrets in the EXE or repo. |
| Test guild/account | Single-guild membership authorization is implemented for `1549012880215638086`; no individual user allowlist is used. `docs/SERVER-INSTALL.md` documents server prerequisites, not staging acceptance evidence. | Approved disposable guild member and bot arrangement plus consent to use a test account for manual login. No real account ID or live membership was verified. |
| Windows test identity | Local user `WLTInstallerTest` is enabled. The current developer account passed synthetic DPAPI tests in ordinary PowerShell. | `C:\Users\WLTInstallerTest` does not exist locally and there is no recorded interactive logon, owned product profile or permission check. A separate standard-account session or disposable VM must be provisioned and verified. |
| Synthetic SavedVariables | Six `.lua` fixtures exist under `tests/fixtures/addon_beta`; `login.lua` contains a synthetic Druid. Qt integration tests also create temporary synthetic records and a fake WoW tree. | Copy an approved synthetic fixture into the disposable test account. A real game/client layout and addon loading remain unverified and require separate approval. |
| Qt EXE | `build/qt-candidates/qt-dev-20261030-203816/dist/PepeLevelTrackerQt.exe` exists, version 0.2.0, 58,416,559 bytes, SHA-256 `db59d9d511aaf38f985fa64ee8186474665eb19bd62e8def98061729ebbedc5a`. Frozen offline UI and isolated-profile smoke passed in phase 3.1; hash was rechecked locally. | No staging login/sync or clean-machine acceptance. |

## Receiver selection boundary

Phase 3.3 adds an explicit staging launch guard in source; see
`QT-OAUTH-STAGING-PREP.md`. The phase 3.1 frozen EXE described below predates
that guard and must be rebuilt before any staging network test. The earlier
offline receiver-selection sequence remains historical evidence only.

The Qt GUI's **Edit private receiver** calls `QtBackend.set_receiver()`, which
delegates to `ReceiverSettings.select()`. That method validates a bare HTTPS
origin and assigns a separate receiver-scoped profile. A local in-memory test
selected `https://staging.example.invalid`, checked profile isolation and made
no network request; the Qt suite passes 11/11. The EXE includes this code.

Important: an empty product profile still displays the legacy default receiver
origin until the operator changes it. Startup does not request the receiver,
and automatic sync defaults off in an empty profile, but clicking **Log in**
before selecting staging would contact that default. In the test account,
keep network access disabled until the distinct approved staging origin has
been selected and verified. Never copy a production profile or credentials.

## Ordered staging gates and acceptance criteria

1. **Approve topology and secrets** — identify the separate receiver host,
   database, HTTPS origin, callback, guild and pilot user. Correct the
   `LoadCredential`/env documentation mismatch in a reviewed deployment plan.
   PASS only when all non-secret identifiers and secret-delivery paths are
   independently verified. Stop before host changes without authorization.
2. **Provision isolated Windows identity** — interactive standard account or
   disposable VM with its own loaded profile, no production profile copy and
   only synthetic files. PASS when DPAPI tests work under that account and
   the candidate hash matches the recorded value.
3. **Configure receiver offline** — launch the EXE in that account with
   networking disabled, choose the approved staging HTTPS origin through
   Edit private receiver, restart and verify the same receiver/profile. PASS
   only if no production origin is selected and no network call occurred.
4. **Verify local data only** — select the synthetic `GuildLevelTracker.lua`
   and, if approved, a disposable WoW-shaped tree. PASS when previewed
   name/realm/class/level match the fixture and no game files change.
5. **Verify staging HTTPS and OAuth** — after explicit approval, enable only
   the staging route, check TLS/Host/callback from the test account, sign in
   with the allowlisted Discord test user and confirm its numeric ID. PASS
   only if handoff succeeds, no token appears in evidence/logs and logout
   invalidates the receiver session.
6. **Verify registration and sync** — explicitly register one synthetic
   character, test the five-character limit, manual and stable-write auto
   sync, outage/retry, acknowledged unregister and private default. PASS only
   against the isolated DB with expected counts and no GUI freeze or foreign
   file modification.
7. **Later native gates** — tray restart and reboot, signed/verified EXE
   autostart, actual addon loading and install/uninstall require a separate
   disposable VM and further approval. The current candidate is not an
   installer and has not passed those gates.

The first concrete external step is approval of the isolated OAuth staging
topology and a corrected credential-delivery plan. The first safe local step
after that is an interactive standard Windows test profile; neither step has
been executed here. Real end-to-end checks are **BLOCKED — MANUAL VERIFICATION
REQUIRED** until these resources exist.
