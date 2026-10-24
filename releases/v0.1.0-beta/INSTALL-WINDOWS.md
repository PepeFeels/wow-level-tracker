# WoW Forever Level Tracker Windows 0.1.0-beta

HOLD: no usable Windows package exists. Do not run the legacy development client
as a replacement for the agreed browser-authentication flow.

Planned package: WoWForeverLevelTracker-Windows-v0.1.0-beta.zip.
Planned layout: WoWForeverLevelTracker\WoWForeverLevelTracker.exe, INSTALL.md,
and CHANGELOG.md. A ZIP alone is not an installer and does not promise autostart.

Before these instructions can be completed, verify and record:
- Supported Windows versions, executable build provenance and clean-install test.
- Exact local extraction/launch, update and removal steps tested as a normal user.
- User-selected SavedVariables account/path and safe handling of multiple accounts.
- Actual Discord browser sign-in, verified guild membership, enrollment selection,
  consent, cancellation, expired/replayed sessions, and same-account recovery.
- Actual credential storage, token revocation and uninstall behavior. DPAPI source
  code exists, but Windows integration still needs execution.
- Connection/offline/error behavior against the implemented enrollment/update API.

No browser URL, callback endpoint, public API address, login button or recovery
command is specified here because the necessary implementation is missing.
Do not ask testers to supply server secrets or manually edit enrollment databases.
Do not embed private deployment configuration or real user data in the package.

Once a tested package exists, obtain it and SHA256SUMS.txt from the approved
GitHub prerelease and compare:
    Get-FileHash .\WoWForeverLevelTracker-Windows-v0.1.0-beta.zip -Algorithm SHA256
A checksum detects changed bytes; it does not independently authenticate a publisher.
