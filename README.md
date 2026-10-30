# WoW Forever Level Tracker

Windows companion and `GuildLevelTracker` addon for syncing levels of characters that their owner explicitly registers with a private Discord-connected receiver.

## Development status

This checkout is the local `feature/v1.1.0` development branch. The application version remains **0.2.0** until the v1.1.0 release gates pass. This repository currently has no verified Windows installer candidate. Do not treat a source checkout, successful compilation, or historical beta archive as an installer for ordinary users.

The native build, Inno Setup packaging, isolated install/upgrade/uninstall, real Forever client compatibility, staging Discord flow, and panel update checks are tracked in [the product roadmap](docs/PRODUCT-ROADMAP.md). Windows work that has not been executed is marked **BLOCKED — MANUAL VERIFICATION REQUIRED**.

## Product behavior

- The addon captures character name, class, and level into its own `GuildLevelTrackerDB` SavedVariables. It does not contact Discord or upload data.
- The Windows app reads the selected SavedVariables file, signs in through the system browser, and stores credentials with Windows-protected storage. Only explicitly enrolled characters are synchronized.
- The receiver verifies account membership and character ownership. Public overview visibility is a separate per-character choice.
- SavedVariables and unrelated addons are user data. Install, update, repair, and uninstall operations must never copy or delete them. GuildOS is a separate third-party project and is never managed by this product.

## Current development

See [docs/PRODUCT-ROADMAP.md](docs/PRODUCT-ROADMAP.md) and [docs/PRODUCT-DECISIONS.md](docs/PRODUCT-DECISIONS.md) for implementation state, executed test evidence, and blockers. The [Swedish Windows guide](docs/INSTALLATION-1.1.0-SV.md) describes the intended flow and the isolated acceptance steps; it does not claim an installer has been built or tested.

Do not use real credentials, live registration, production services, or real game files for destructive tests. No push, merge, deployment, or public release is authorized by this development task.
