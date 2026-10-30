# Version 2: Windows handoff (0.2.0)

**Superseded for the current Issue #15 branch:** use
[Immersive Classic development and acceptance](ISSUE-15-IMMERSIVE-CLASSIC.md)
for current defaults, WLTTest account validation, Credential Manager/profile,
tray, cleanup choices and CI/native gates. This file retains earlier evidence.
The owner-approved `ssh -F /dev/null` attempt subsequently reached the socket
stage but failed with `socket: Operation not permitted`; no sandbox bypass was
attempted. Startup approval is already granted; usable execution access is still
required. The current task authorizes a development branch and draft PR only.

Status: **under development, not production**. Branch `ver2` starts at
`e4e7399` from `feature/v0.2.0-windows-product`; application version stays 0.2.0.
Existing untracked `.wlt-ipc-test/` is preserved and excluded from the source
export. Archive/manual build remains available without an IPC helper.

## VM approval and prerequisites

The owner explicitly approved starting `WLT-Windows11-Test` for isolated 0.2.0
build and testing from `ver2`. This supersedes the earlier startup prohibition.
Use existing permissions and network paths only; additional administrator
privileges or network openings need separate approval. No host configuration,
protected system file, production service or real game-data change is authorized.
Neither VBoxManage nor PowerShell is available in the current Linux environment;
VM state, snapshots and guest prerequisites have not been independently verified.

**Current blocker: SSH client configuration permissions prevent connection from
this execution environment.** The owner supplied an existing VM SSH route; see
the latest preflight below. Startup approval has been granted and does not need
to be requested again. Host-side inventory commands, if still needed:

```sh
VBoxManage showvminfo "WLT-Windows11-Test" --machinereadable
VBoxManage snapshot "WLT-Windows11-Test" list
```

Verify this is the disposable test guest, with no real game/profile/credentials
or writable production shares. If the guest is not disposable or has no suitable
snapshot, prepare an isolated guest/snapshot before acceptance tests. Starting
the approved test VM uses:

```sh
VBoxManage startvm "WLT-Windows11-Test" --type gui
```

An interactive standard `WLTInstallerTest` account, transfer access to the source
archive, CPython 3.12.10 x64, hash-locked build dependencies and independently
approved Inno Setup 6.3+ `ISCC.exe` with trusted SHA-256 are required. Provisioning
an account or machine-wide tools may require the VM administrator. No admin
permission is needed for the intended per-user product install.

Follow [Windows installer verification](WINDOWS-INSTALLER-VERIFICATION.md) for
exact transfer, build, fixture preservation, repair/uninstall and login/reboot
commands. Its verifier produces a candidate and evidence, never installs it.
Use only synthetic data; authentication/sync needs an approved isolated receiver,
never the configured production receiver. Native tests are
**BLOCKED — MANUAL VERIFICATION REQUIRED** until executed.

## GitHub publication

The latest user instruction requires **new explicit publication approval after
authentication is resolved**; the earlier branch-push approval no longer applies.
The intended repository is `git@github.com:PepeFeels/wow-level-tracker.git`.
No merge or main change is authorized. Remote inspection failed with `Permission denied (publickey)` outside
the sandbox; `gh auth status` reports no login. Do not alter protected SSH config
or copy private keys. Publication requires working authorized GitHub credentials.
After restoring access and obtaining publication approval, inspect remote `ver2`
before any push; never force-push. The intended command, only if no
divergence/foreign branch exists, is:

```sh
git push --set-upstream origin ver2
```

Publishing a branch does not authorize Actions dispatch, release, deployment,
Build 7 replacement. VM startup has separate approval as recorded above.

## Access preflight after startup approval

Executed in the current Linux environment on 2026-10-30:

- Confirmed branch `ver2`, HEAD `3600c2c` before this documentation update.
  Existing `.wlt-ipc-test/request.txt` contains only `WLT_IPC_TEST`; preserved.
- `command -v VBoxManage`, `virtualbox`, `powershell.exe`, `pwsh` found none.
  `/usr/lib/virtualbox`, `/opt/VirtualBox`, `/dev/vboxdrv` and the standard
  current-user VirtualBox configuration/VM directories were absent.
- `/mnt` and `/media` were empty. No host/VM connector is available in the tools.
  No current-user SSH config supplied an existing host connection.
- Read `/opt/wlt-ipc/protocol.py`: version 1, maximum request 4096 bytes,
  exact request fields `version`, `request_id`, `action`; only `ping` is allowed.
  This module offers no VM inventory/start/build/test action. A protocol module
  alone does not establish an operational, secure file transport or host access.
  `/var/lib/wlt-ipc/requests` and `responses` exist, but no request was submitted.
  No protected helper, permissions, services or network configuration was changed.

No native build or test was executed. Installation, application launch,
autosync, autostart/login/reboot, uninstall and reinstall are all
**BLOCKED — MANUAL VERIFICATION REQUIRED**. The previous Linux result remains
311 run, 295 passed, 16 skipped; it is historical evidence, not a new Windows run.

At that preflight, continuing required an existing approved host connection or the host-side
inventory/start commands above and make the isolated guest available through an
existing approved access path. Do not send passwords, SSH keys or real profiles
in chat. A new helper deployment, administrator change or network opening must
be reviewed separately; no generic shell or unrestricted SSH bridge is permitted.

## Latest preflight: supplied VM SSH route

The owner reports a working existing tunnel to the isolated Windows guest:
`WLTTest@127.0.0.1:2223`, identity file
`/home/codex-dev/.ssh/wlt_windows_vm`, expected Windows identity
`desktop-olccu1s\wlttest`. No new network opening or administrator permission
is authorized. The existing verifier currently requires `WLTInstallerTest`;
this account-name difference must be resolved before running its installer mode,
while retaining its isolated-account and non-administrator checks.

Executed from this environment:

```sh
ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes -i /home/codex-dev/.ssh/wlt_windows_vm -p 2223 WLTTest@127.0.0.1 whoami
```

Result: exit 255, before guest authentication:
`Bad owner or permissions on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf`.
This is a local SSH configuration rejection; neither VM reachability nor guest
identity was verified here. The protected configuration was not modified, no
alternate configuration bypass was attempted, and no SSH escalation was requested.
The user requested immediate reporting of access blocks for a limited approved
handoff. Access is still required before any native build or acceptance run.

Reverified the existing source ZIP, archive SHA-256, exact membership, all 137
file sizes/hashes and `ver2`/`3600c2c` provenance. Package:
`/tmp/wlt-ver2-0.2.0-20261030/WoWForeverLevelTracker-0.2.0-WindowsVerification.zip`.
SHA-256: `e937986484c05b2998a46f7a2db8f7a6969645157ccab15c7fdabad1a381e30f`.
It contains the tested client/build sources and earlier handoff documentation;
subsequent access-status documentation is in this working tree.
No EXE/Setup artifact or new Windows test result exists from this attempt.
