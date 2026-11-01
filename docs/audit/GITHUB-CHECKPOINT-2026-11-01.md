# GitHub checkpoint before computer migration — 2026-11-01

## Repository state

- Product version: `0.2.0` (`windows/product_version.py`).
- Branch: `feature/v1.1.0`.
- Remote: `origin https://github.com/PepeFeels/wow-level-tracker.git`.
- Current HEAD before the proposed checkpoint:
  `97089b73fa5fe63e41bc98e6b35782a77d6be2fa`.
- After `git fetch origin`: local branch is 2 commits ahead and 0 behind
  `origin/feature/v1.1.0`.
- The two already committed but unpushed commits are `337e293` and `97089b7`.

No commit or push was performed by this audit.

## Proposed checkpoint set

Before this report was added, the worktree contained 35 modified tracked files,
one tracked deletion and 54 new project files. This report is one additional new
file. The proposed checkpoint intentionally includes:

- all current source, test, documentation, deployment-template, workflow-adjacent
  tooling and installer-source work;
- the OAuth staging v2 unit/template/package documentation and Ubuntu audit;
- updated `PRODUCT-ROADMAP.md`, `PRODUCT-DECISIONS.md` and README migration steps;
- the 1.8 MB dashboard design reference, which has no embedded PNG metadata;
- deletion of the obsolete `tests/test_single_user_pilot.py`, replaced by the
  guild-membership authorization tests. Git history retains the deleted file.

The deletion must be part of the owner's explicit checkpoint approval.

## Files intentionally not versioned

`.gitignore` now covers secret/credential files, database sidecars, all local
`.venv-*` environments, backups and temporary files, executables, MSI/ISO media,
build outputs and logs. No file was deleted during this preparation.

The local tree contains 51,952 enumerated ignored paths, primarily `build/` and
three virtual environments. Three ignored build subtrees could not be traversed
by the current sandbox identity; they remain under the already ignored `build/`
boundary. Notable local-only files include:

- `.venv-qt-build/` (6,860 files were previously exposed as untracked);
- `build/.wlt-installer-test-credential.xml` (contents were not read);
- `tests/test_qt_client.py.backup-before-error-regression`;
- `windows/qt_client.py.backup-before-error-handler-fix`;
- all generated build/dist evidence, VM media, logs and local archives.

The two backup files are older snapshots of the current files (current versions
contain hundreds of later additions/changes). They remain on disk but will not
follow GitHub. Copy them separately before retiring the old computer only if the
raw historical snapshots are still wanted; do not commit them as production
source.

## Security review

The complete proposed text-source set passed the repository's source-package
credential scanner after two false-positive synthetic/documentation literals
were clarified. Additional filename- and signature-based scans found no private
key block, GitHub token, AWS key, Google key, Slack token or bearer credential.
No database or SavedVariables file is a commit candidate.

Both `receiver.env.example` files contain identifiers/placeholders only and no
OAuth client secret or bot token. The Discord Guild ID and existing private
receiver hostname are identifiers already intentionally documented by this
project, not authentication credentials. Personal host profile/machine paths
were removed from new audit text. The disposable VM's fixed test-account SID is
retained as an acceptance identity check; it grants no access and is not a
credential.

The new dashboard PNG is 1,792,265 bytes and contains no PNG metadata fields.
No proposed file approaches GitHub's 100 MB per-file limit.

## Tests and Actions review

Executed without building an installer or release:

- full source discovery: 469 tests; result was not green (`1` failure, `190`
  errors, `13` skips). Native Tk/Tcl and DPAPI tests fail in the current sandbox
  environment. The real OAuth-race failure and two source-scanner errors found
  in that run were corrected afterward;
- focused post-fix Python run: 116 tests passed across OAuth races, source
  packaging, guild authorization, staging v2 packaging, installer safety, Qt
  installer/provenance/client and startup;
- four PowerShell VM/installer regression scripts passed;
- `git diff --check` passed (Git printed only line-ending conversion warnings).

Native DPAPI/Tk/GUI, real installer, VM, game and live OAuth tests remain
**BLOCKED — MANUAL VERIFICATION REQUIRED**. They are not marked passed.

All seven existing GitHub Actions workflows were statically reviewed and are
unchanged by this checkpoint. They declare `contents: read`, contain no
`${{ secrets.* }}` reference and have no release-publication job. A push to the
`feature/**` branch triggers the ordinary Python checks workflow; installer and
candidate workflows remain manual or restricted to their documented triggers.

## Proposed commands after approval

Run from this exact worktree only after reviewing `git status`:

```powershell
git switch feature/v1.1.0
git add -A
git status --short
git commit -m "Checkpoint v0.2.0 development and OAuth staging v2"
git push origin feature/v1.1.0
```

The push would publish the two existing ahead commits plus the new checkpoint
commit. HTTPS fetch access works; GitHub write authentication/branch policy has
not been tested because no push was attempted.

## Decision

The source tree is **READY FOR GITHUB CHECKPOINT**, subject to explicit owner
approval of the complete staged set, the tracked test-file deletion, the commit
message and publishing all three currently unpushed commits. This is checkpoint
readiness only, not release, deployment or functional-acceptance readiness.
