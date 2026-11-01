# Qt 1.1.0 Run15 installer hash consistency — 2026-11-01

Status: **PASS — package/configuration verified locally; not mounted or run in
the VM.**

## Run13 blocker and correction

Run13's installer and `acceptance-config.json` correctly used installer SHA-256
`9aa55924bbb30ecf1ce49c1d9df046b30e6663c2c8577401f034a91231f1cc94`, but
`suite.ps1` retained the previous installer hash
`0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6`. The
suite now loads `$installerHash` from `acceptance-config.json`; it has no
hard-coded current-installer hash.

The ISO builder now calls `Assert-WltAcceptanceHashConsistency` before creating
the staging directory. It compares the real installer file hash, the generated
configuration value, and the suite, acceptance and addon script references.
It rejects a mismatch, a literal installer hash in a consumer script, or a
missing config reference. The helper and its regression are included in Run15.

## Run15 artifacts

- ISO: `build/qt-vm-acceptance-20261101-run15-hash-consistency/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
- ISO SHA-256: `d7022ed3cfaac8eb52a1cd110eb9ed3b856a31fb6efb3811b8af1744fb771dc9`
- Installer SHA-256: `9aa55924bbb30ecf1ce49c1d9df046b30e6663c2c8577401f034a91231f1cc94`
- Qt EXE SHA-256: `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41`
- Baseline installer SHA-256: `0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d`
- Builder and independent extraction checks verified all 10 payload manifest
  entries. The acceptance config and both installer hashes match their files;
  the old current-installer hash occurs in zero packaged PowerShell scripts.
- All 7 packaged PowerShell scripts parse without errors. No profiles,
  credentials, tokens, DPAPI, SQLite or database-shaped files are included.
- The actual artifact/config/source consistency helper was run against the
  extracted ISO, exercising the same artifact/config checks the suite performs
  before a scenario. VM identity and offline checks still require the guest.

## Tests

- Hash-config PowerShell regression: **PASS**. It verifies a matching real
  installer/config, and rejects wrong expected hash, wrong config hash, a
  hard-coded suite hash, a hard-coded acceptance hash and a missing consumer
  config reference.
- `tests.test_qt_windows_installer`: **16 passed**.
- Run13 installer and Qt EXE were reused without rebuild.
- No VM, user profile, registry, snapshot, GuildOS, server or production state
  was changed. No commit, push or release was performed.

## Next acceptance

Run15 is the first package with consistent current-installer hash references.
Use its `suite.ps1` for I06 after verifying the interactive standard-user
session and the ISO in the guest. I06 exercises repair; it does not require a
clean profile, but requires the current verified install, no active Qt process
and the test's existing explicit installer/test-mutation approvals. Other
scenarios requiring a clean baseline remain separate. Run15 has not been
mounted or executed.
