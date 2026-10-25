# Windows candidate validation and remaining publication gates

Current client changes and exact Windows/PROD commands are documented in
[CLIENT-STEPS-1-4-VERIFICATION.md](CLIENT-STEPS-1-4-VERIFICATION.md).
That document supersedes the historical console/no-autostart descriptions below.
The current candidate uses a native GUI and optional per-user startup; actual
Windows build and sign-in evidence are still required.

Implementation status, not release approval. No candidate ZIP is produced while
actual Windows, live OAuth configuration and addon target evidence are missing.

## Runtime and native build

windows/browser_client.py uses Python's standard library, local modules
credential_vault.py, savedvariables.py and install_selection.py, Windows DPAPI,
and the user's browser. No Discord client secret or third-party HTTP client is
needed on Windows. The bundled timezone database is required for Europe/Stockholm
selection on systems without IANA timezone data. The candidate remains a console
application; it has no scheduler, autostart installer or background service.

windows/build-beta.ps1 delegates to tools/build_windows_beta.py. It builds the NEW
browser_client.py workflow, not the legacy level_client_candidate.py preview.
It requires a native Windows x64 CPython 3.12 virtual environment, an explicitly
specified exact Python patch version and exactly the build distributions recorded
in build-dependencies.json (pip is allowed as environment tooling). Pin that Python
installer/runtime and its checksum in the actual build-machine record. Do not
claim byte-identical executable reproducibility before comparing real builds.

requirements-build.lock pins eight package versions to exact Windows x64/universal
wheel SHA-256 values obtained from public PyPI metadata. No packages were installed
in this task. Provisioning a Windows build environment requires separate approval;
use a new isolated venv and the lock with --require-hashes --only-binary=:all:,
preferably an approved offline wheelhouse. Never install build packages globally.
The build script itself never installs, updates, downloads or publishes packages.

Run on the actual Windows build machine, after approved provisioning:
    .\windows\build-beta.ps1 -Python <venv-python.exe> -ExpectedPythonVersion <exact-3.12.x>

The process refuses existing build/windows-beta and build/windows-beta-work.
It runs relevant source tests with ZERO skips permitted, uses PyInstaller onefile
console mode with tzdata and ctypes dependencies, then runs the generated EXE's
--help, --check-runtime and the frozen acceptance test. The latter uses actual
DPAPI and a mocked-Discord loopback receiver for enrollment, updates, credential
rotation/revocation and logout. Build logs, dependency/source provenance and an
EXE SHA-256 are retained; none is a final distribution ZIP or release approval.
No Linux-generated EXE is accepted. The old preview builder remains unchanged.

A separate clean Windows user/machine without Python must then validate the EXE,
file selection, DPAPI persistence, real default-browser launch, normal-user operation,
copy/extract installation, updates and removal. Automatic browser API tests mock
os.startfile intentionally; they do not demonstrate an actual interactive launch.
Windows 10/11 x64 are validation targets, not a claimed supported matrix yet.

## Addon validation without a game client

An existing compiler and make built official Lua 5.1.5 under
build/lua-runtime-5.1.5-verified, using tools/build_lua_runtime.py and the SHA-256
published at https://www.lua.org/ftp/. No make install, system package, sudo,
system PATH update or interpreter replacement occurred. The initial rejected
archive-extraction attempt remains separately preserved under build/.

Use WLT_TEST_LUA to select the local interpreter for test_addon_beta.py.
All 13 addon tests now pass, including six executable methods (seven scenarios
when both duplicate fixture orders are counted). luac -p also passes for the
addon, harness and all fixtures. This is trusted synthetic execution only; never
execute user-supplied SavedVariables. Lua 5.1.5 is not asserted to be Forever's
embedded version, and the old interpreter is not bundled with either release.

The manifest's Interface value remains absent pending trustworthy target-client
evidence. Host Lua success cannot establish WoW API/event signatures or real
SavedVariables serialization/persistence. These are still addon release blockers.

Correct intended addon location:
    C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns\GuildLevelTracker
It must contain GuildLevelTracker.toc and Tracker.lua directly. Confirm the actual
supported game installation before copying; the path is not build/API evidence.

## Security review: blockers versus later improvements

Blockers before usable guild/private BETA distribution:
- Native Windows build and frozen DPAPI acceptance are not executed here: the
  available Windows host exposes unusable Python aliases and no usable runtime.
- Real registered Discord application, exact callback/origin and controlled
  identity/membership login must be verified. No hostname or credentials are chosen.
- Guild-departure enforcement is now implemented and synthetically tested: fresh
  server-side lookups gate updates/enrollment/rotation, confirmed departure hides
  owned characters and revokes tokens, and same-owner rejoin recovery needs a new
  login. Real server-only bot configuration/access and controlled Discord validation
  remain required. Detection occurs on requests, not through a running gateway.
  See OAUTH-DEVELOPMENT.md for bounded outage behavior and preserved reservations.
- Validate HTTPS ingress, request limits and rate enforcement before exposing this
  development server. Existing per-process counters reset on restart and must not
  be presented as durable public abuse controls. No staging/PROD changes authorized.
- Addon target compatibility evidence, actual Windows clean-machine/browser tests,
  dependency/license/privacy review and final artifact-byte review remain required.
- Finish user instructions for the verified artifacts, then satisfy both readiness
  gates and assemble/hash the exact two ZIPs. Never substitute internal archives.

Later improvements, unless rollout requires them earlier:
- Shared durable OAuth/session store for multiple workers. A deliberately single
  process with restart-invalidated login sessions is coherent for an explicitly
  restricted test environment; multiple workers are currently unsupported.
- Durable centralized rate counters are required for public/multiworker deployment;
  their absence does not prevent isolated synthetic or controlled local tests.
- Background scheduling, GUI/installer conveniences and auto-update are optional
  product scope, not functions the current console candidate claims to provide.

Existing Phase 1 schema, registrations, legacy handler semantics and old test
archives are preserved. Logout clears only the browser session locally, including
expired/offline cases; character credentials remain active until explicit revoke.
Offline logout reports that remote revocation was not confirmed. Unique atomic
vault temporary files preserve unrelated files, and credential reads are bounded.
