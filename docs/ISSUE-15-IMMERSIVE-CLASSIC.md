# Issue #15 — Immersive Classic development and acceptance

Primary specification: https://github.com/PepeFeels/wow-level-tracker/issues/15
(read with all comments; none were present). Application version remains **0.2.0**.
This is development source, **not a verified release candidate**.

## Inventory, baseline and repository boundary

- Local baseline: `ver2` at `3600c2c`, with pending GUI correction and handoff
  documentation. All pending work was preserved in checkpoint `363947f` on the
  new isolated branch `feature/issue-15-immersive-classic`.
- Read-only GitHub inventory found main at
  `303554e37626f2e71c90247e86ccd186b3f0ba4f`. It includes newer Build 7 path,
  parsing, visibility and authorization fixes than the local checkout. Relevant
  source changes were reconciled using common product ancestor `79365a6`, without
  changing main, switching to a planning branch, or overwriting live files.
- Existing OAuth uses receiver-owned PKCE/handoff, guild/owner checks, private
  registration and per-character credentials. The safe Lua parser, changed-data
  deduplication, bounded retries, DPAPI fallback and installer ownership guard
  already existed. They are reused, not counted as new acceptance evidence.
- Publishing this isolated branch and a **draft PR** is explicitly requested by
  the user. No merge, release, production deploy, real game data, other bot,
  Home Assistant or countdown change is authorized. Existing Actions files and
  server service definitions are not modified by this work.
- The remote PR must preserve remote-only files and release records rather than
  replacing main's tree with an older local snapshot. Only reviewed source paths
  belong in the PR; no build outputs, private configuration or profiles.

## Requirement coverage

“Implemented” below means source behavior with the stated test boundary. It does
not mean Windows acceptance, real Discord validation or release approval.

| Requirement | Implementation/evidence | Remaining gate |
|---|---|---|
| Classic Navy, Overview/Settings/About | Separate `ImmersiveWindow` entry point, exact palette, General/Synchronization/Appearance/Diagnostics, table renderer, 1100x720 default and 850x560 minimum | Native geometry/readability/accessibility at 100–225%; Cinzel is used when installed, is not bundled and requires an approved redistributable font asset |
| Existing GUI correction | Two requested table rows, empty receiver error row hidden; original strict native geometry/row assertions retained and passed in hosted Windows CI | The WLTTest VM needs a sufficiently large actual desktop; real Win11 visual review remains |
| Tray and lifecycle | Win32 shield/W status icon; double click/keyboard open, Open/Exit menu, X hides only with a working tray, manual second launch requests Open, taskbar restart recovery | Native interactive desktop, Explorer restart, logout/login/reboot and no duplicate instances |
| Autostart default ON | Default-checked per-user installer task uses `--background`; existing foreign/fallback registration and explicit disable on repair preserved | Native Inno compile and actual login/reboot. Portable/source runs do not register startup |
| Setup wizard | Discord → file → register; explicit preview/confirmation, saved step and resume, completion validates session/file/local acknowledged registration | Interactive staging OAuth, cancellation/restart/error/DPI acceptance |
| Credentials/settings | New owned `%LOCALAPPDATA%\WoWForeverLevelTracker` root; primary generic Windows Credential Manager storage, bounded payloads, logout tombstones; native and frozen roundtrip passed in CI; existing DPAPI read-only fallback only in explicitly selected receiver-bound profile | Actual WLTTest interactive logon. Windows network-only logons may have no credential set; no insecure fallback is added |
| Autosync default ON | Fresh profile only; two observations ≥2s apart; exact observed content dispatched, safe parser, changed-record deduplication, manual sync works when automatic is off | Native file replacement/game-save behavior, network recovery and sleep/resume |
| Last successful sync and diagnostics | Per-receiver UTC last-success only after a fully successful actual send; skips/partial failures never invent success; 100 fixed-field events, bounded reads and atomic writes | Native persistence and disk-error acceptance |
| Network/auth | Verified HTTPS and no redirects, 10s socket timeout and 30s receive deadline, 5/15/45s automatic backoff plus jitter, Retry-After pause, no repeated permanent token/payload errors | DNS/open timeout is still subject to OS resolver behavior; real TLS/offline/rate-limit tests needed |
| Expired login | SIGN IN shown; session-dependent operations require a valid session; no unsupported refresh endpoint is invented | Existing character credentials are independently authenticated by the receiver; they do not require a fresh Discord login for each sync |
| Registration and unregister | Existing explicit `/enroll`; new documented `/registrations/unregister` staging route, ownership check, token revocation, visibility off, original reservation retained; client changes vault only after matching ack | New route is NOT deployed. Old servers return 404 without local deletion. Original owner re-enrollment after unregister remains unsupported and is disclosed |
| Read-only file discovery | Bounded account-directory scan, multiple candidates require Browse/choice, blank initial path, no automatic registration | Authentic Forever account layout and game output require approved native/game testing |
| Addon install/update/remove | Exact two-file allowlist plus own marker, application-pinned manifest and hashes, verified known older versions only, bounded reads, durable backup, rollback, external edits preserved, locked-file errors explicit | Native locks/reparse/race tests; UI currently trusts the bundled manifest only. Historical releases require separately reviewed trusted manifests before automatic upgrade |
| Unknown/modified addons | Refused and preserved; no approval checkbox can convert unknown ownership into verified ownership | This intentionally follows permanent AGENTS.md: unknown ownership cannot be overridden by generic approval |
| Running game | No process killing; accessible owned files can be installed; result distinguishes files installed from game loaded | In-game TOC/API and reload/logout behavior unverified; no claim of addon compatibility |
| Uninstall | Separate unchecked local-data/addon options; silent uninstall preserves both. Product-only credential targets and exact owned files; unknown files, SavedVariables, other addons and server registrations preserved | Real uninstall, failure/cancel, reinstall/repair/upgrade and rollback tests. Addon cleanup precedes optional local-data cleanup; these two opt-ins are not a single cross-resource transaction |
| Application updater | No unauthenticated updater or silent installer execution added | **Not implemented**: approved trust root/signing identity, authenticated manifest/feed contract, stable/development channel metadata and signed packages are external prerequisites. About remains explicitly pending; no false update dot |
| Reproducible installer and rollback | Existing locked CPython 3.12.10 builder and provenance-gated Inno pipeline extended with new required tests; candidate outputs must be fresh | Trusted ISCC binary/hash, native compilation, clean-machine install and genuine forward upgrade. Byte-identical EXEs/installers are not established |

## API contract: staging only

`POST /registrations/unregister`, bearer Discord session, JSON
`{"name":"Character1","realm":"ExampleRealm"}`. Validate identity, configured
authorization and original ownership in the existing SQLite transaction. Revoke
active character tokens, mark registration inactive, hide overview, preserve
character ID/name/realm/level and original owner. Return
`200 {"status":"unregistered","name":"Character1","realm":"ExampleRealm"}`.
Repeating for that original owner returns the same acknowledgement. Foreign or
absent identity is denied. No automatic unregister runs on missing local files.
This is additive to the existing receiver; no migration or production request
is executed. Session renewal is not in the existing API and is not guessed.

## Test evidence

### Latest Windows CI — fixes verified, installer acceptance still pending

- Remote code checkpoint `7e8795f`, local code checkpoint `c6d879f`.
  [Native development run 41098194825](https://github.com/PepeFeels/wow-level-tracker/actions/runs/41098194825)
  **passed**, using CPython 3.12.10 and the exact locked dependency set.
  Required native tests passed without skips, then freezing, DPAPI/Credential
  Manager runtime smoke, frontend import/UI smoke and frozen integration passed.
  This proves a development EXE exists, not that Setup/install/upgrade passed.
- [Windows preview/full source run 41098194641](https://github.com/PepeFeels/wow-level-tracker/actions/runs/41098194641)
  **356 tests, 348 passed, 8 optional Lua/frozen-source skips, zero failures/errors**.
  Original strict geometry/row tests and new 100–225% DPI matrix passed.
- Real hosted desktop log: **1024x768 → 1680x1050 → restored 1024x768**.
  Root cause was a too-small real desktop, not a need to override wm limits.
  Canonical-path and exact LF-payload regressions also passed on Windows.
- [Development EXE and evidence ZIP](https://github.com/PepeFeels/wow-level-tracker/actions/runs/41098194825/artifacts/12997930637),
  **12,282,417 bytes**, expires **2026-11-06**. ZIP SHA-256:
  `a7202ae34a23360cf80533c94b1ca7b110da932952d218207741366c9d056c34`.
  Contains `windows-beta/WoWForeverLevelTracker.exe`, `windows-beta/SHA256SUMS.txt`,
  native/frozen logs and `windows-beta-work/provenance.json`. This is the ZIP
  checksum, not a claim of the individual EXE digest; read and verify that digest
  from the included checksum/provenance before using the EXE in the isolated VM.
  The archive is not a Setup package and does not by itself include an installed
  addon beside the EXE. The Inno builder stages those assets from verified source.
- Real WLTTest installation, uninstall choices, autostart login/reboot, genuine
  forward upgrade, staging Discord, signed application updater/feed and authentic
  Forever behavior remain **BLOCKED — MANUAL VERIFICATION REQUIRED**. No Inno
  Setup binary was compiled and no production resource was changed.

The earlier run records below are retained as failure/correction evidence.

- PR #16: https://github.com/PepeFeels/wow-level-tracker/pull/16, initially
  published at remote 8214b04. GitHub Linux+Lua run 41094647852 executed
  **352 tests, 333 passed, 19 skips, 0 failures/errors**. Python/source CI also
  passed. Remote main remained 303554e; published source blob hashes and all
  deploy/release paths were independently compared and preserved.
- Initial Windows preview run 41094647830 executed **352 tests**, failing with
  **45 subtest/assertion failures, 1 error, 8 skips**. The native candidate run
  41094648018 correctly stopped before freezing; no candidate was fabricated.
  Logs identified Windows 8.3/long-path comparisons, CRLF conversion changing
  the pinned TOC checksum and the hosted desktop capping 1100 to 1028 pixels.
- Follow-up source fixes: canonicalize an unlinked remembered path before
  comparing validated installations; canonicalize the synthetic expected root;
  force LF checkout bytes with .gitattributes (also included in source exports).
  Hash tests still require exact payload bytes, not normalized input.
- The disposable GitHub-hosted runner gets a supported temporary display mode
  of at least 1600x1050 through documented EnumDisplaySettings/ChangeDisplaySettings.
  No application maxsize or assertion changes. No registry-persistent flags,
  privilege elevation or VM/normal-user display changes. Unsupported modes
  explicitly BLOCK the run; previous mode is restored in finally. The helper
  refuses regular or self-hosted execution and accepts only native/preview build
  actions. Its three model tests and eight detection tests passed on Linux.
  New Windows CI results must be checked before claiming either fix verified.
- Follow-up Linux regression: `build/issue15-windows-followup-linux/results.json`,
  **356 run, 337 passed, 19 native/frozen skips, 0 failures/errors**. The later
  frozen-runtime smoke enhancement adds an actual Credential Manager roundtrip
  under a unique temporary synthetic target with exact cleanup, and imports the
  new frontend in --check-ui without opening a real profile. Its native execution
  remains pending; the relevant 19 Linux controller/platform tests passed
  (3 native skips). No new real credentials are created or copied.
- Iteration 1: `build/issue15-iteration1/results.json`: **334 run, 316 passed,
  18 native/frozen skips, 0 failures/errors**.
- Iteration 2: `build/issue15-iteration2/results.json`: **344 run, 326 passed,
  18 native/frozen skips, 0 failures/errors**.
- Final review regression: `build/issue15-review-linux/results.json`: **349 run,
  330 passed, 19 native/frozen skips, 0 failures/errors**; per-test evidence is in
  regression.log. The last setup-button change was followed by all six focused
  Immersive controller tests passing. Earlier security review evidence is retained
  in `build/issue15-final-linux/` (347 run, 328 passed, 19 skips).
  Linux Python 3.14.4, project venv, Pillow 11.3.0, existing verified Lua 5.1.5.
- `compileall`, `git diff --check` and four source-verification packaging tests
  passed. Source export also completed its allowlist/credential-pattern review.
- Final startup preservation follow-up: 11 startup tests (9 passed, 2 native
  skips) plus 9 receiver-profile tests (8 passed, 1 native skip), zero failures.
  Manual enable now refuses a generic startup value owned by a foreign/fallback
  installation, in addition to installer/uninstall preservation. Build 7's
  separately named startup value and install directory have explicit regressions.
  Main's resolved-path receiver-profile tests are retained for native correctness.
- The new read-only-permission development CI workflow checks Linux source and
  exact CPython 3.12.10 Windows native/frozen evidence; it deploys nothing and
  produces no release. CI status must be inspected separately after draft PR
  publication; configuration is not evidence of an executed passing run.

GitHub publication uses the authorized connector and a new branch based on
remote main's tree, overlaying reviewed product source only. Remote release,
service and unrelated documentation files are preserved. Local ver2-based
history remains preserved separately; remote and local commit IDs need not
match. Do not force-push one history over the other. Source ZIP provenance records
the exact local snapshot used for handoff, not a claim that the two trees are
identical outside the reviewed product source.
- Focused addon, profile cleanup, startup, GUI/controller, preferences, installer
  safety and source-package tests were executed after their changes. All use
  synthetic temporary files/credentials. No source test is install acceptance.
- Windows/PowerShell/Inno and genuine browser Discord acceptance were not run
  from this environment. Every critical native skip is
  **BLOCKED — MANUAL VERIFICATION REQUIRED**, never PASS.

## Exact Windows handoff

SSH route supplied by owner: WLTTest@127.0.0.1 port 2223, existing key/tunnel.
The last authorized `ssh -F /dev/null` attempt was blocked with
`socket: Operation not permitted`; no sandbox bypass, protected configuration
change or new network opening was attempted. Continue via an existing approved
limited transfer/execution path. Starting WLT-Windows11-Test is already approved.

1. Transfer the **new** source-verification ZIP, MANIFEST.json and SHA256SUMS.txt;
   verify archive/member hashes and extract into a new WLTTest directory. Do not
   reuse old v0.2.0 ZIPs, EXEs, provenance or previous build output.
2. Use an interactive **standard** WLTTest session in the disposable VM. The
   verifier now allows exactly WLTTest or WLTInstallerTest through `-TestAccount`,
   verifies actual identity, rejects Administrators membership, existing installed
   product/profile/startup in installer mode, and creates no account itself.
3. Provision approved CPython **3.12.10 x64**, locked build venv, trusted Inno
   Setup 6.3+ and independently approved ISCC SHA-256. Do not invent the checksum
   by trusting any random local compiler. Signing material is still required.
4. Use a sufficiently large desktop for the existing 1403x925 tests. Capture
   `winfo_screenwidth/height`, `maxsize()`, actual geometry and Tk version if
   assertions fail. Do not relax assertions or force window-manager limits.

```powershell
# In the new verified source directory, using the existing approved build venv:
& $buildPython -I -B -m unittest discover -s tests -p test_immersive_native.py -v
if ($LASTEXITCODE) { throw 'Native integration failed; retain evidence' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\verify_windows_candidate.ps1 -Source $source -Python $buildPython -ExpectedPython 3.12.10 -InstallerVerification -TestAccount WLTTest -InnoCompiler $iscc -InnoCompilerSha256 $approvedIsccSha256
if ($LASTEXITCODE) { throw 'Build failed; do not install' }
```

For an offline visual preview, no real profile/network/credential access:

```powershell
& $buildPython tools/preview_windows_gui.py --immersive --state receiver-expanded --size 1100x720 --dpi 200
```

The existing detailed WINDOWS-INSTALLER-VERIFICATION.md is the base matrix, with
these changed expectations: select WLTTest, autostart default-checked for a fresh
install, new profile root, new entry point close-to-tray, separate Exit, and two
unchecked optional cleanup choices. Test old profile and foreign startup
preservation, both cleanup choices OFF, each ON separately, modified addon
refusal, locked-file rollback, same-version repair and reinstall. Use only the
synthetic fixtures and an approved **staging** receiver. Configure that staging
receiver before clicking SIGN IN; never authenticate against the legacy default
production receiver for tests. Do not invent a newer version or fake provenance
to simulate upgrade. A new verified genuine version is needed for forward upgrade.

## Release/rollback gates

No Setup installer is ready from this work. A native development EXE now exists
in the linked CI artifact, with provenance and checksum. The source ZIP is a test
handoff, not an installation candidate. Retain old build evidence, Build 7 and its separate
profile/startup. Do not migrate, copy or delete game SavedVariables.
Addon transactions retain their own exact-file backups; incomplete rollback
reports the backup path and refuses to overwrite concurrent external changes.
Do not restore unknown content automatically. Restore a VM snapshot only through
an approved test procedure, never a production machine.

Before RC acceptance: every required native/frozen test without skips; actual
installation, tray, login/reboot, autosync, uninstall options, repair/reinstall,
real supported upgrade, TLS/offline/rate-limit recovery, staging Discord sign-in
and owner-bound registration/panel; authentic Forever loading and read-only saves;
trusted update metadata/signatures and signing; font redistribution and visual/
keyboard review; complete artifact SHA-256/provenance. Obtain explicit production
release/deployment approval only after this evidence exists.
