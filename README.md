# WoW Forever Level Tracker

Windows companion and `GuildLevelTracker` addon for syncing levels of characters that their owner explicitly registers with a private Discord-connected receiver.

## Release status

The current product version is **0.2.0**. Work on branch `feature/v1.1.0`
includes a separate Qt 1.1.0 private-beta development candidate, but that does
not change the released product version. The candidate is unsigned, unpublished
and not approved as a public release. Native installation acceptance, signing,
real-game compatibility and live OAuth acceptance remain incomplete; see the
[product roadmap](docs/PRODUCT-ROADMAP.md) and
[final preparation audit](docs/audit/QT-1.1.0-FINAL-PREPARATION-2026-11-01.md).

## Product behavior

- The addon captures character name, class, and level into its own `GuildLevelTrackerDB` SavedVariables. It does not contact Discord or upload data.
- The Windows app reads the selected SavedVariables file, signs in through the system browser, and stores credentials with Windows-protected storage. Only explicitly enrolled characters are synchronized.
- The receiver verifies account membership and character ownership. Public overview visibility is a separate per-character choice.
- SavedVariables and unrelated addons are user data. Install, update, repair, and uninstall operations must never copy or delete them. GuildOS is a separate third-party project and is never managed by this product.

## User documentation

- [Installation guide (Swedish)](docs/INSTALLATION-1.1.0-SV.md)
- [User guide (Swedish)](docs/USER-GUIDE-1.1.0-SV.md)
- [Troubleshooting (Swedish)](docs/TROUBLESHOOTING-1.1.0-SV.md)
- [Release notes](docs/release/v1.1.0-github-release-draft.md)

## Current development

See [docs/PRODUCT-ROADMAP.md](docs/PRODUCT-ROADMAP.md) and [docs/PRODUCT-DECISIONS.md](docs/PRODUCT-DECISIONS.md) for implementation state and decisions. The Swedish guides distinguish intended user steps from features and compatibility that are still blocked.

The latest repository migration inventory and security/test review is in the
[GitHub checkpoint audit](docs/audit/GITHUB-CHECKPOINT-2026-11-01.md).

Do not use real credentials, live registration, production services, or real game files for destructive tests. No push, merge, signing, deployment, or public release is authorized by this development task.

## Continue development on another Windows computer

Prerequisites:

- Git for Windows and PowerShell 7;
- 64-bit CPython 3.12.10 for the locked Qt/native toolchain;
- Lua 5.1 only when running the addon regression suite;
- Inno Setup only for a separately approved installer build. Its compiler must
  be independently hash-approved; do not build or publish an installer merely
  to restore a development checkout.

Clone and select the checkpoint branch:

```powershell
git clone https://github.com/PepeFeels/wow-level-tracker.git
Set-Location wow-level-tracker
git switch feature/v1.1.0
git status --short --branch
```

Create local environments instead of copying an old virtual environment:

```powershell
py -3.12 -m venv .venv-qt
.\.venv-qt\Scripts\python.exe -m pip install -r requirements-panel.txt
```

For the pinned native Qt toolchain, use a separate environment and the reviewed
hash lock. Availability of the exact wheels is an external prerequisite:

```powershell
py -3.12 -m venv .venv-qt-build
.\.venv-qt-build\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r windows/requirements-qt-build.lock
```

Run source tests without producing an installer or release:

```powershell
.\.venv-qt-build\Scripts\python.exe -B -m unittest discover -s tests -v
```

Local `build/`, `dist/`, virtual environments, databases, credentials,
SavedVariables, logs, VM media and backup copies are intentionally not stored in
Git. Recreate tool environments and use only separately authorized secret
provisioning; never copy credentials into the checkout.

Current NO-GO gates include OAuth staging v2's missing private HTTPS route to
loopback port 18871, blocked privileged database/config verification and
unapproved credential provisioning. Its service remains disabled and inactive.
The Qt candidate also remains blocked on the outstanding native installer,
signing, game and real OAuth acceptance described in the roadmap. Do not modify
GuildOS, existing Ubuntu services, Tailscale or Discord settings while restoring
the development environment.
