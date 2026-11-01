# Product decisions

## 2026-11-01 — OAuth staging v2 Ubuntu completion gate

- Do not write v2 `receiver.env` until the existing Client ID and Guild ID have
  been compared by an authorized identity and a private HTTPS endpoint actually
  targets loopback 18871. The current endpoints on 443, 8443 and 10000 belong to
  Home Assistant or existing integrations and remain unchanged.
- Reusing the Discord application does not authorize copying the OAuth client
  secret or membership bot token. Provisioning either credential requires
  separate approval and a non-logging privileged path.
- Keep the v2 unit disabled and inactive. Runtime/package hashes and static
  imports pass, but privileged database/schema and protected-config checks are
  **BLOCKED — MANUAL VERIFICATION REQUIRED**. See the Ubuntu completion audit.

## 2026-11-01 — OAuth staging v2 isolation

- Do not reuse the unverified 18870 staging database. V2 is fixed to loopback
  port 18871, a new `-v2` user/unit/config/source tree and a new-only
  `/var/lib/wlt-oauth-staging-v2/staging.db` initializer.
- Hide both existing staging and pilot source/state paths with systemd
  `InaccessiblePaths`; combine `ProtectSystem=strict` with a single v2
  `ReadWritePaths`. Preserve all v2 state during rollback.
- Keep credentials outside the archive and environment. Require ZIP and member
  hash verification plus absent-resource/path checks before any host mutation.
- No Tailscale route or public exposure is part of this package. Transfer,
  account/path creation, credential provisioning, unit installation/start and
  rollback mutations all require later explicit operator approval.

## 2026-11-01 — isolated Level Tracker staging boundary

- Use a new loopback listener on `127.0.0.1:18870`, dedicated user and source,
  and only `/var/lib/wlt-oauth-staging/staging.db`; never copy, migrate, query or
  write `pilot.db` or any backup as part of staging.
- Keep `ProtectSystem=strict`, allow writes only below the staging state
  directory, and make `/var/lib/wlt-level-tracker` inaccessible to the staging
  process. Refuse existing DB paths and any symlinked or unexpected destination.
- Package only the explicit receiver dependency closure, nonsecret config,
  staging unit and instructions. Credentials remain external systemd credential
  files. Keep staging undeployed until the owner separately approves Ubuntu work.
- The repository's authoritative legacy product version remains `0.2.0`; an
  offline staging archive is not a v1.1.0 release or installer acceptance.

## 2026-11-01 — Discord guild membership authorization

- Replace the development receiver's one-user policy with membership in Discord
  guild `1549012880215638086`. The receiver pins this Guild ID, requests only OAuth
  `identify`, and checks each identified user through Discord's member endpoint
  using the server-only bot credential. No user-ID allowlist or positive cache is
  part of the new policy; API uncertainty denies access.
- Keep character ownership and per-character bearer checks. Recheck guild
  membership for OAuth handoff and authenticated data/capability operations.
  Local logout and owner-scoped credential revocation validate the session locally
  and remain available during Discord outages because they only remove access.
- Do not trust forwarded client-IP headers for rate limits behind a proxy. Use
  bounded pre-auth budgets and digests of verified login/session/character tokens;
  evaluate trusted edge abuse controls before any public exposure.
- Keep the existing client origin and `/oauth/callback` contract. Do not change
  live server credentials, Discord registration, Tailscale Serve/Funnel, or deploy
  this development implementation without separate approval.
- Evidence and test limitations: `docs/audit/DISCORD-GUILD-MEMBERSHIP-AUTHORIZATION-2026-11-01.md`.

## 2026-11-01 — beta addon persistence gate

- Keep `Interface: 16001` unchanged: it matches reports for WoW Forever beta
  1.60.1, but actual addon/API compatibility is unverified.
- Limit first addon use to a disposable game profile with synthetic data. Beta
  reports describe SavedVariables not reloading after restart; do not rely on
  addon persistence for real character data until verified in the target game.
- The Windows client may be evaluated as a private beta, but the addon is not
  cleared for real-data use. Preserve the app's read-only SavedVariables path
  and explicit, product-only addon installation.

## 2026-11-01 — v1.1.0 limited private distribution

- Distribution scope is a limited group of known recipients connected through
  Tailscale. The existing private receiver address is intentional and is not a
  secret; preserve the working endpoint/configuration. Keep authentication and
  server authorization enabled and do not expose the receiver publicly.
- A local review bundle is prepared, but no publication is authorized. It is
  unsigned, and the addon `Interface` value and live game compatibility remain
  unverified. See the final preparation audit for exact hashes and open gates.

## 2026-11-01 — Qt acceptance remains before first install

- Retain `WLTTest` only for read-only v0.2.0 evidence; its Administrators
  membership does not satisfy native acceptance.
- Use guest account `WLTInstallerTest` for both clean Qt scenarios and a
  separately snapshotted, synthetic owned-v0.2.0 upgrade base. Never copy the
  existing WLTTest profile or credentials.
- A verified offline ISO is prepared but unattached. Disable the unexpectedly
  bidirectional text clipboard before attaching it. Guest Phase A collection,
  account creation, ISO attachment and process exit require later authorization.
- Count a stable PyInstaller onefile bootloader plus its one application child
  as one logical instance. Tk and Qt application children must never overlap.
  See `docs/audit/QT-1.1.0-VM-READINESS-2026-11-01.md`.

## 2026-11-01 — Qt VM preflight stop

- After this initial preflight, the owner approved backup and isolation.
  A 15-file D: backup was SHA-256 verified; only `WLT-Windows11-Test` was
  isolated and started. It reached the `WLTTest` sign-in screen. No verified
  guest credential exists in this session, so guest data and standard-account
  checks stopped before any installation. See
  `docs/audit/QT-1.1.0-VM-ISOLATION-2026-11-01.md`.
- Reverified both Qt 1.1.0 candidate hashes and the installer payload/provenance.
- `WLT-Windows11-Test` exists and is off. Its active NAT and host integration
  settings fail the acceptance plan's isolation gate. Existing snapshots are
  listed, but restore and independent backup are unverified.
- No guest account, profile or token inventory is possible while the VM is off.
  Do not start installation until isolation, a disposable standard guest account
  and synthetic-only data have been verified. No VM setting was changed during
  the initial preflight; the later authorized isolation is recorded above.
- A read-only guest preflight script and I01–I16 matrix were prepared in
  `docs/audit/QT-1.1.0-VM-PREFLIGHT-2026-11-01.md`.

## 2026-11-01 — Separate Qt 1.1.0 installer line

- Keep the Tk/0.2.0 release version, installer builder and Inno Setup source
  unchanged. Qt uses its own 1.1.0 version, installation identity and process/
  installer mutexes. Qt and Tk share one Run value to prevent both clients from
  starting after a verified Tk-to-Qt startup migration. Migrate only an exact
  command with the owned Tk marker; preserve foreign values and restore the old
  Tk command on Qt uninstall only when the Qt command is still present and the
  old installation is still verified. Installer behavior remains unverified
  until native Inno/VM tests run.
- Package only the provenance-verified Qt EXE, the two allowlisted
  GuildLevelTracker addon files and non-secret product metadata. Do not write to
  a WoW folder during installation or migrate SavedVariables.
- Read legacy Tk GUI preferences without modifying the old profile. Do not
  import account credentials; explain that the user must sign in again.
- Qt installer compilation/VM acceptance, legacy autostart transition behavior,
  production OAuth/game verification and code signing remain open. Do not call
  this candidate production ready.

## 2026-10-31 — Staging upload diagnostics

- Preserve the one-shot first POST and `pending` state until manual channel
  reconciliation. Never automatically retry an uncertain POST outcome.
- Report HTTP status, bounded numeric Discord code and only recognized, safe
  error messages. Suppress arbitrary response text and transport exception text
  because either could contain credentials or private data.
- Ubuntu tests with the same bot token returned HTTP 403 with urllib's default
  User-Agent and HTTP 200 with `WoWLevelTracker-Staging/0.2.0`. Send that
  explicit User-Agent from the staging client for both POST and PATCH. Live
  multipart publication and the outcome of earlier POSTs remain unverified.

## 2026-10-31 — Discord staging PNG panel candidate

- Reuse the repository PNG renderer and read the OAuth staging SQLite database
  through a read-only connection. Publish only active `is_public=1` rows;
  private test characters stay out of the image and message.
- Pin the test channel to `1566027274179055676`. Use a new bot-authored
  message and save its ID in a separate private state directory. An uncertain
  first POST requires manual reconciliation before another attempt.
- Prepare a dedicated Unix user, systemd service/timer and runtime paths.
  Reuse the staging membership bot token only through `LoadCredential`,
  subject to permission review. No server install or Discord message is
  authorized yet. See [panel handoff](DISCORD-STAGING-PANEL.md).

## 2026-10-30 — End-of-day checkpoint

- Record the verified Qt EXE and isolated OAuth staging synchronization in
  [the development checkpoint](DEVELOPMENT-CHECKPOINT-2026-10-30.md).
- Keep the product at 0.2.0 development candidate; the binary, staging SQLite
  database and local login profile are outside Git. Resume with branch/status
  checks, then read-only staging verification and separate panel testing.
- Preserve production Discord/server functions and the GuildOS boundary.

## 2026-10-30 — Qt phase 3.4 OAuth staging package

- Built a separate versioned Ubuntu ZIP from the four transitive OAuth
  receiver modules, the new-only DB initializer, two staging templates and
  the installation note. A manifest hashes every payload member; the ZIP
  hash covers the manifest. No existing staging installation or user data
  is packaged.
- Offline package import/schema/service smoke and 15 synthetic receiver
  tests passed with Python 3.12.10. Python 3.14.4 and Ubuntu systemd/TLS
  acceptance are not locally available and remain manual gates.
- No deployment, network request, production receiver change or commit.

## 2026-10-30 — Qt phase 3.3 OAuth staging preparation

- Prepared a separate OAuth staging unit with `LoadCredential=` for the two
  exact server secrets, a separate nonsecret environment template and a
  new-only database path. Proposed loopback port 18869 and private HTTPS
  port 10000 are provisional until checked on the Ubuntu host.
- Source Qt staging mode requires an explicit nonproduction HTTPS receiver,
  uses a separate local profile and disables autostart. The existing frozen
  EXE does not contain this guard and is not approved for staging network use.
- No service, route, Discord application, database or Windows test profile
  was provisioned. See `QT-OAUTH-STAGING-PREP.md` for the ordered gates.

## 2026-10-30 — Qt phase 3.2 staging inventory

- Local inventory confirms the Qt candidate hash and safe receiver-profile
  selection with synthetic data. See `QT-STAGING-INVENTORY.md`.
- The old staging service template uses the shared-token receiver, while Qt
  needs the OAuth receiver. The OAuth pilot unit lacks the systemd credential
  delivery now required by receiver code. No deployment or host check occurred.
- `WLTInstallerTest` exists locally but has no verified interactive profile.
  Real staging tests remain blocked pending approved isolated resources.

## 2026-10-30 — Qt frozen development candidate

- Built a separate unshipped PySide6 EXE from `qt_client.py`, with exact asset
  and product-addon allowlists and isolated output. Version remains 0.2.0.
- Frozen Qt/resource and isolated-profile launch smoke passed. No Tk build,
  installer, production service or real game/profile action changed. See
  `QT-WINDOWS-CANDIDATE.md` for hash and acceptance limits.

## 2026-10-30 — Qt phase 2.2 staging preparation

- Expanded synthetic Qt binding and real-client/fake-transport tests; all 10
  Qt tests pass. Busy-state guards prevent receiver or SavedVariables changes
  during worker operations. Tray now exposes explicit resume.
- DPAPI tests pass as the ordinary Windows user; staging resources and a
  verified EXE for autostart remain external gates. See
  `QT-STAGING-TEST-PLAN.md`. No production or game operation was performed.

## 2026-10-30 — Phase 2.1 identity and DPAPI audit

- Keep the verified Discord ID as identity and display fallback. Display name
  requires a separately approved optional handoff field from the verified
  Discord provider response; no protocol or server code changed.
- DPAPI WinError 2 is specific to the sandbox token/profile mismatch. Ordinary
  user PowerShell passes the native tests. Do not alter encryption code or
  require elevation. See `QT-PHASE-2.md`.

## 2026-10-30 — PySide6 phase 2 development candidate

- Added a separate Qt backend bridge and live Qt entry point while preserving
  Tk as the packaged fallback. No server API or installer change.
- Safe synthetic GUI/backend tests pass. Real Discord display name is absent
  from the existing OAuth contract; native acceptance remains blocked. See
  `QT-PHASE-2.md`.

## 2026-10-30 — PySide6 phase 1.1 visual implementation

- The offline prototype now uses the provided logo and nine original class
  PNGs, with reference-matched layout and a real Windows screenshot. See
  `QT-PHASE-1-1.md` for the visual review and distribution rights caveat.
- No backend, Tk client, installer or release behavior changed.

## 2026-10-30 — PySide6 phase 1 prototype

- Added an offline Qt shell in `windows/qt_prototype.py` and separate QSS.
  Tk entry point, backend, authentication, synchronization and packaging are
  unchanged. Phase 2 integration requires a controller adapter and approval.
- Real class PNGs and an owned WoW Forever logo are absent locally. Class
  artwork licensing and redistribution must be reviewed before packaging.
  See `QT-PHASE-1.md` for architecture and verification limits.
- Local PySide6 is unavailable and local Tcl cannot initialize Tk. Native
  prototype launch, 1920 × 1080 screenshot and Tk launch are **BLOCKED —
  MANUAL VERIFICATION REQUIRED**. No installer or external service was used.

## 2026-10-30 — v1.1.0 development handoff

- Created local `feature/v1.1.0` from the clean `fix/issue-15-formatting`
  branch as requested. This authorizes local development and commits only; no
  push, merge, release, service/panel change, or Build 7 replacement follows.
- Keep the authoritative product version at 0.2.0 until the actual v1.1.0
  acceptance gates pass. Do not label an unbuilt artifact 1.1.0 or infer
  staging/game/install acceptance from source code or historical CI evidence.
- The current environment cannot execute its Windows Store `python.exe`/
  `py.exe` stubs, and has no discoverable `ISCC.exe`. Native build, test and
  installer work is **BLOCKED — MANUAL VERIFICATION REQUIRED** pending a
  provisioned, isolated Windows environment and independently verified Inno
  compiler. Staging OAuth/receiver credentials and disposable game fixtures are
  also unavailable; never substitute production services or real user data.
- Root README and Swedish installation handoff were updated to state the real
  status and required user flow. GuildOS remains outside product ownership and
  all installer operations.

## Native development candidate passes; RC remains blocked

- Windows native/frozen run 41098194825 at remote 7e8795f passed with CPython
  3.12.10 and locked packages, including actual Credential Manager smoke and
  original strict GUI tests. Windows full-source run 41098194641 passed 356
  tests with 8 optional skips and no failures. No test relaxation was needed.
- Hosted display was temporarily changed from 1024x768 to supported 1680x1050
  and restored. This validates the environment diagnosis. 8.3 canonical paths
  and pinned LF checkout bytes were also verified on Windows.
- A development EXE/evidence artifact exists (12997930637, 41098194825), not a
  Setup installer or accepted RC. Its ZIP SHA-256 is in the Issue #15 audit.
  Source/frozen CI cannot substitute for real standard-account install, uninstall,
  autostart/reboot, genuine upgrade, staging Discord or authentic game testing.
- Stop at the actual external gates: approved ISCC/hash and isolated execution
  access, staging OAuth resources, signing identity/trust/feed contract. Do not
  manufacture an updater trust root or production-release approval.

## Windows CI findings for draft #16

- GitHub connector publication succeeded without shell SSH. Remote main and
  protected release/service trees were verified unchanged. Draft #16 is not RC
  acceptance. CI supplied real native evidence: Linux+Lua passes; Windows
  candidate stops on failures before freeze.
- Resolve remembered paths only after link/reparse rejection, matching the
  canonical installation roots. Tests compare canonical fixture identities,
  including an alias regression. Do not weaken the selection contract.
- Pin exact LF source/payload bytes using .gitattributes; never normalize unknown
  installed addon bytes before checking ownership/hash. Include attributes in
  the source verification package and Windows source transfer.
- Strict GUI tests need a large enough real desktop. Only the disposable
  GitHub-hosted runner may temporarily choose a supported mode and restore it;
  no persistent registry flag/admin/network changes, no wm maxsize workaround
  and no assertion relaxation. Unsupported display support is a real blocker.

## Issue #15 — isolated Immersive Classic development

- User explicitly requested Issue #15 as primary spec, isolated branch, staged
  implementation/testing, draft PR and eventual verified RC. Created
  feature/issue-15-immersive-classic from ver2; saved inherited work in 363947f.
  Version remains 0.2.0. Branch/PR publication is authorized; merge, production
  release/deploy and unrelated systems remain unauthorized.
- Read main 303554e via GitHub connector, reconciled newer relevant source via
  common product ancestor 79365a6 and retained strict native assertions. Do not
  revert remote release/service/Actions files when publishing the development PR.
- New entry point uses ImmersiveWindow and owned WoWForeverLevelTracker profile,
  preserving Build 7 and legacy profiles. Windows Credential Manager is primary;
  old DPAPI reads are explicit-profile fallback only. No installer migration of
  SavedVariables or credentials is allowed.
- Tray unavailable means remain visible/close exits, never an invisible stranded
  process. Fresh installer autostart defaults on with --background; repair must
  preserve explicit OFF and foreign startup. Fresh-profile autosync defaults on,
  but never enrolls a character without confirmation and server acknowledgement.
- Addon updates accept only trusted known manifests and unchanged owned payload.
  Unknown ownership is refused despite Issue #15's generic approval suggestion:
  permanent AGENTS.md requires verified ownership. No GuildOS operation exists.
- Unregister is an additive staging-only API with original-owner reservation,
  idempotent acknowledgement, revocation/hiding and no automatic deletion on
  missing files. No production endpoint was changed or contacted. Re-enrollment
  of an inactive reservation remains unsupported.
- Signed updater/feed/channel trust and an approved signing identity are absent;
  do not substitute an arbitrary SHA-256, fake signature or permissive updater.
  Native/interactive Discord/Inno/VM tests remain BLOCKED — MANUAL VERIFICATION
  REQUIRED. See ISSUE-15-IMMERSIVE-CLASSIC.md for the complete coverage matrix.

## Native GUI failures: minimal layout correction under ver2

- User reports 181 native tests with initial geometry and two row-clipping
  failures. Preserve all native assertions/build gates. Treeview now requests
  two rows; an empty receiver-error label no longer reserves a font-line row.
- Initial 1092x718 versus requested 1100x720 remains unresolved pending actual
  Windows screen/maxsize metrics and logs; do not force WM limits or guess a
  border/DPI offset. No geometry workaround is added.
- Relevant Linux runs: 38 tests, 35 passed, 3 native skips, zero failures/errors.
  Native rendering is BLOCKED — MANUAL VERIFICATION REQUIRED. See
  GUI-NATIVE-FIX-0.2.0.md for diagnosis, transfer and exact Windows rerun commands.

## Supplied Windows VM tunnel — SSH preflight blocked

- User supplied an existing approved SSH route to WLTTest@127.0.0.1:2223 using
  an existing dedicated VM key and reported the WLTTest guest identity.
  GitHub publication remains unauthorized.
- Read-only whoami attempt failed locally with exit 255: SSH rejected permissions
  on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf. No VM identity or build was
  verified. Respect the user's request to report access blocks immediately;
  do not alter protected config or bypass it with alternate SSH settings.
- Existing source archive and all 137 members passed checksum/provenance checks.
  Native acceptance remains BLOCKED — MANUAL VERIFICATION REQUIRED. The supplied
  WLTTest account differs from the verifier's WLTInstallerTest requirement and
  must be handled explicitly without weakening isolation or using admin rights.

## 2026-10-30 — VM start approved, host access unavailable

- The owner approved starting WLT-Windows11-Test for isolated ver2/0.2.0 build
  and install/start/autosync/autostart/uninstall/reinstall testing using only test
  accounts/data. New administrator privileges or network openings require separate
  approval. No production service, main or real Windows/game installation changes.
- GitHub publication now requires new explicit approval after authentication is
  resolved. Earlier publication authorization is superseded.
- Existing host access was investigated read-only. No VirtualBox/PowerShell tool
  or usable host connection is available. The protected /opt/wlt-ipc/protocol.py
  supports ping only; it was not modified and no requests were submitted.
  VM state cannot be independently verified; no native build/test occurred.
- Record Windows acceptance as BLOCKED — MANUAL VERIFICATION REQUIRED, retain
  previous Linux evidence, and request an existing approved host access path.
  Startup approval is already granted; do not ask for it again.

## 2026-10-30 — Version 2 development branch and recovery

- User authorized local `ver2` from the current development head e4e7399 and
  publication of that branch only. Version remains 0.2.0; main/merge/release and
  production changes remain unauthorized. GitHub access is blocked by missing
  credentials, not by lack of branch-publication approval.
- Autosync retries in bounded groups of three, then pauses five minutes before
  retrying an unchanged failed snapshot. Changed valid content resets backoff;
  successful snapshots remain deduplicated. This permits outage recovery without
  requiring a new game save or repeated manual intervention.
- Disabling client autostart preserves a registry entry redirected to another
  installation, matching the installer's preservation policy.
- Use a readable parchment/bronze Classic-inspired palette with existing native
  controls and original fantasy icons. Native DPI/visual checks remain blocked.
- VM WLT-Windows11-Test remains off by explicit instruction; startup requires
  separate approval. Use archive transfer and existing verifier, no IPC helper.
  See VER2-WINDOWS-HANDOFF.md and INSTALLATION-0.2.0-SV.md.

## 2026-10-28 — v0.2.0 foundations

- Preserve existing Tk GUI, OAuth, per-character DPAPI vaults, receiver isolation,
  sync and autostart. The development baseline is checkpoint
  `64dbefa3491f280a2de8426202e412d1e5f522f2`. No live deployment is part of this work.
- `windows/product_version.py` is the authoritative Windows product version.
  Application title/About, native PE version resource, installer, artifact name
  and provenance import it. The historical addon version remains independent
  until actual game compatibility and addon packaging are verified. Version
  starts at 0.2.0; patch advances follow completed, verified user-facing changes.
  Foundations do not imply completion of the native installer milestone.
- Use Inno Setup, per-user `PrivilegesRequired=lowest`, one stable product AppId
  and a fixed LocalAppData application directory. Target actual x64 Windows
  (`x64os`); ARM emulation is outside this validation scope. No Python installation is
  needed by end users. Setup bundles the frozen EXE and addon assets, but does
  not yet write into game folders. The addon installer belongs to v0.3.
  Official reference: https://jrsoftware.org/ishelp/topic_setup_privilegesrequired.htm
- No automatic closing/killing processes. Existing GUI acquires an additional
  fixed installer guard mutex while retaining its old per-profile mutex. Setup
  uses AppMutex and disables automatic Restart Manager shutdown. A pre-existing
  EXE without product metadata blocks installation rather than replacing an
  unknown portable/Build 7 fallback. Native race/upgrade/uninstall tests remain
  mandatory. Official references:
  https://jrsoftware.org/ishelp/topic_setup_appmutex.htm and
  https://jrsoftware.org/ishelp/topic_setup_closeapplications.htm
- Uninstall preserves the DPAPI profile, SavedVariables and game folders. It
  removes startup only when its command points exactly to this installation;
  an entry redirected to an older fallback is preserved. Same-version reinstall
  is the planned repair path; neither repair nor uninstall is verified yet.
- Detection is additive to the legacy date-based SavedVariables selector. It
  reads standard/fixed-drive hints, both registry uninstall views and a previous
  user selection, inspecting hints and immediate children only. It checks a
  Windows executable header and local/shared Data directory. Folder names are
  not compatibility claims. It never launches a discovered executable or writes
  addon/game files, and rejects symlinks/junctions before accepting a target.
- Automatic discovery preselects one candidate, preserves a valid previous
  choice, and asks the user when ambiguous. Manual Browse accepts nonstandard
  paths. Only a validated selection is persisted; no credentials are touched.
- Installer builds require matching native EXE provenance, successful non-skipped
  source/frozen tests, current product/addon/installer sources and an independently
  approved compiler SHA-256. No compiler is downloaded automatically. Builds use
  fresh output directories and retain logs, checksums and compiler provenance.
  This is a reproducible procedure, not a claim of byte-identical binaries.
- The new Windows CI workflow is manual-only and uploads development evidence,
  not a release. It has not been dispatched: pushing or running it in GitHub
  requires approval. Signing certificates and an approved update trust root are
  unavailable. SHA-256 detects corruption; it does not establish publisher
  authenticity. Unsigned candidates cannot satisfy release/update acceptance.

## 2026-10-28 — isolated installer verification and third-party boundary

- AGENTS.md permanently forbids managing GuildOS, a third-party project, in every
  version. Packaging, repair, migration and uninstall must remain exact product
  allowlists. Tests assert our six owned payload files and no recursive deletion.
- A product.json file is not sufficient ownership evidence. Inno requires our
  exact installation-owner.txt marker in an existing directory, checks reparse
  points on ancestors and every payload target, and applies ownership/location
  checks before uninstall. Compiler output is confined to checkout/dist.
- Native acceptance uses a new standard WLTInstallerTest account or disposable VM
  and synthetic fixtures; no normal-user profile, registration or game files are
  copied. Existing verifier gains an opt-in installer mode rather than a parallel
  build runner. Fixture hashes detect changes to synthetic game/unrelated files.
- Existing package_local_candidates.py gains source-only export with allowlists,
  credential-shaped literal checks, reproducible ZIP membership and SHA-256
  manifests. Server deployment files and live config are excluded. This is not
  the legacy beta binary package and makes no native acceptance claim.
- Read-only GitHub checks found no new workflow on main and no remote feature
  branch. workflow_dispatch needs default-branch availability; push/merge require
  explicit approval. There is no approved ISCC checksum or Windows execution
  evidence yet. Local Windows transfer avoids a GitHub publication dependency.
- Same-version reinstall tests repair only. Genuine forward upgrade and Build 7
  migration stay blocked until separate verified candidates and an isolated plan
  exist. Never change a manifest/version or real fallback to simulate success.


## 2026-11-01 ? Qt v1.1.0 local candidate and autostart transition

- The Qt build and installer remain isolated from the Tk/0.2.0 installer chain.
  Qt uses the shared Run slot to avoid duplicate launches and only migrates a
  verified owned Tk command whose executable matches its SHA256SUMS. Unknown,
  modified or redirected entries and the known separate Build 7 Run value are
  refused; Inno task visibility follows the same eligibility predicate. Native
  registry/rollback behavior remains untested.
- Final candidate `qt-dev-20261101-010350-build7guard` passed 168 source tests
  and five frozen command tests. The final Inno installer compiled cleanly;
  full suite passed 454 with 13 skips. Hashes and evidence are in
  `docs/audit/PHASE-1.1-QT-INTEGRATION.md`.
- Do not call this PROD-ready: native installer upgrade/rollback/uninstall, actual
  Windows DPI/manual UX, target WoW Forever Lua compatibility, real staging OAuth,
  approved Authenticode signing and release distribution remain acceptance gates.
