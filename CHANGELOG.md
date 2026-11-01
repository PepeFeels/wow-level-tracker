# Windows product changelog

## 1.1.0 — Qt private beta candidate (not publicly released)

- Separate Qt release/version and installer contract from the unchanged Tk/0.2.0 chain.
- Provide per-user Windows installation, explicit addon installation, first-run setup, tray operation, autostart controls and automatic synchronization preferences.
- Preserve existing user profiles and SavedVariables during install, repair and default uninstall; do not import legacy authentication credentials.
- Operator-reported Windows 11 results: I05, I06, I09, I11 and I13 PASS on Run15; I01 PASS on an earlier installer. These results do not mean every planned Windows/game scenario passed.
- Intended for a limited recipient group using the existing private Tailscale receiver. No endpoint or authentication configuration was changed for this candidate.
- The installer and EXE are unsigned. Windows 10, full-suite regressions, TOC/game compatibility and several acceptance scenarios remain unverified. See `docs/release/v1.1.0-known-limitations.md`.

## 0.2.0 — development foundations, native acceptance pending

- Issue #15 development branch: Immersive Classic shell, Credential Manager,
  resumable setup, tray implementation, stable-write autosync, bounded diagnostics,
  staged acknowledged unregister, product-only addon transactions and opt-in
  uninstall cleanup. Signed application updates and native acceptance remain
  blocked; this is not a verified RC. See docs/ISSUE-15-IMMERSIVE-CLASSIC.md.
- Continue Version 2 development on `ver2`, retaining application version 0.2.0.
- Recover automatic sync after prolonged outages with a five-minute cooldown
  after each group of three attempts; preserve successful-snapshot deduplication.
- Preserve startup entries redirected to another installation when disabling
  autostart in the client.
- Add parchment/bronze Classic-inspired colors, Swedish installation guidance
  and an explicit approval-gated Windows VM handoff.
- Establish one Windows product version across UI, native build and installer.
- Discover structurally valid WoW clients without depending on folder names or
  dates; choose among installations or browse, and remember a validated choice.
- Add per-user Inno Setup source and provenance-gated Windows installer builder.
- Preserve existing profiles, game data and unrecognized fallback installations.
- Add manual Windows candidate CI and focused detection/installer regression tests.
- Not yet a validated Windows installer or a release; no game addon installation,
  signing, upgrade or repair claim is made.

- Permanently exclude third-party GuildOS from every product-management operation.
- Harden installer ownership/reparse checks and exact payload allowlists; prepare
  isolated Windows verification using existing build/package tools and synthetic
  fixture preservation checks. Native acceptance remains pending.
