# OAuth staging v2 Ubuntu completion audit — 2026-11-01

## Outcome

**NO-GO for the first private functional test.** The installed runtime payload
and systemd unit match the approved v0.2.0 archive, the Python imports succeed,
and the unit remains disabled and inactive. Completion is blocked by two real
external gates:

1. the available `codex-dev` SSH identity has no sudo and cannot read the
   protected archive, database, environment or credential directories; and
2. no private HTTPS route currently targets the v2 loopback listener on 18871.

No service was started or enabled. No server file, route, Discord setting,
database, credential, Home Assistant resource, GuildOS resource or existing
integration was changed.

## Access and safety boundary

The supplied direct login `nolo-admin@192.168.1.162` rejected noninteractive
authentication. The previously verified `wow-codex` alias authenticated as
`codex-dev` with strict host-key checking and the existing key. `codex-dev`
cannot run sudo and cannot authenticate as `nolo-admin`. All successful server
commands in this audit were read-only.

Protected paths behaved as expected from this identity:

- `/var/lib/wlt-oauth-staging-v2` is owned by
  `wlt-oauth-staging-v2:wlt-oauth-staging-v2` with mode 0700;
- `/etc/wlt-oauth-staging-v2` is `root:root` mode 0700;
- `/home/nolo-admin` is not traversable by `codex-dev`;
- database-file metadata, the nonsecret environment and credential-file
  metadata therefore could not be independently read.

The operator-supplied database size/mode baseline (57,344 bytes, mode 0600) is
not promoted to independently executed evidence in this audit.

## Package and installed-file verification

The local approved archive
`build/oauth-staging-v2/v0.2.0-20261101-165925/wlt-oauth-staging-v2-v0.2.0.zip`
was rehashed to
`e59eeb8a08f9f9a3a8e78e182c9425c2fc068c446513ae3db8f113c144ecd5fa`.
Its member set and all eight manifest member sizes and SHA-256 values passed.

The five installed runtime files and installed unit exactly match that approved
manifest:

| Installed file | SHA-256 result |
| --- | --- |
| `receiver/oauth_receiver.py` | match |
| `receiver/enrollment.py` | match |
| `receiver/isolated_receiver.py` | match |
| `receiver/membership.py` | match |
| `tools/init_oauth_staging_v2_db.py` | match |
| `/etc/systemd/system/wlt-oauth-staging-v2.service` | match |

All five runtime files are `root:root` mode 0644. The source root is
`root:root` mode 0755. No symlink was found in the installed runtime payload.
The venv resolves to `/usr/bin/python3.14`; Python reports 3.14.4.

Deviation: `/opt/wlt-oauth-staging-v2` contains only the five runtime files plus
the venv. It does not contain `MANIFEST.json`, the packaged templates or the
packaged installation note. Runtime bytes can still be verified against the
local approved archive, but the server installation is not a complete extraction
of the ZIP and cannot self-verify from `/opt` alone.

## Database verification

The data-directory identity and non-redirection up to its protected boundary
were checked with `namei`. The final database file could not be traversed by
`codex-dev`, so the following required checks remain **BLOCKED — MANUAL
VERIFICATION REQUIRED** under an already authorized privileged identity:

- canonical path and final-file symlink status;
- owner and mode of `staging.db`;
- read-only `PRAGMA quick_check`;
- schema/table/index/trigger comparison with the approved initializer.

No database was opened, copied, reset or modified.

## OAuth identifiers, origin and credentials

The protected existing environments and v2 environment were not readable by
the available identity. Client ID and Guild ID equality therefore remains
**BLOCKED — MANUAL VERIFICATION REQUIRED**. No identifier was guessed and no
secret value was read or printed.

Current Tailscale Serve state was read without mutation:

| HTTPS endpoint | Current target | Assessment for v2 |
| --- | --- | --- |
| `https://nololinux-server.tailccff07.ts.net` | `127.0.0.1:8123` (Funnel on) | Home Assistant; preserve |
| `https://nololinux-server.tailccff07.ts.net:8443` | `127.0.0.1:18868` (tailnet only) | existing integration; preserve |
| `https://nololinux-server.tailccff07.ts.net:10000` | `127.0.0.1:18869` (tailnet only) | existing staging; not v2 |

There is no current HTTPS endpoint targeting `127.0.0.1:18871`. Consequently no
technically correct private v2 origin/callback can be selected from the existing
routes. Creating one would require a Tailscale Serve change, which this task
explicitly forbids. `/etc/wlt-oauth-staging-v2/receiver.env` was not created or
changed.

The unit references the exact external credential paths
`oauth-client-secret` and `membership-bot-token`. Credential contents were not
read. Reusing the Discord application does not authorize copying either secret;
no credential copy was attempted. Separate approval and an authorized secure
provisioning path are still required if those credentials are to be reused.

## Static and service checks

- all four receiver modules imported successfully from the installed venv;
- `systemd-analyze verify` reported no v2-unit error (two unrelated host-wide
  warnings state that obsolete XFS `CPUAccounting=` options are ignored);
- effective unit paths, user/group, port 18871, `ProtectSystem=strict`, the
  single v2 `ReadWritePaths`, v2 `ReadOnlyPaths` and inaccessible old staging/
  pilot paths match the approved unit;
- final state: `ActiveState=inactive`, `SubState=dead`,
  `UnitFileState=disabled`, `NRestarts=0`, no listener on 18871;
- no listener was observed on 18868, 18869, 18870 or 18871 even though the
  pre-existing 8443 and 10000 routes remain configured. This was observed only;
  those integrations were not changed or repaired.

## Files changed by this audit

Server: none.

Repository documentation only:

- `docs/audit/OAUTH-STAGING-V2-UBUNTU-COMPLETION-2026-11-01.md`;
- status entries in `docs/PRODUCT-ROADMAP.md` and
  `docs/PRODUCT-DECISIONS.md`.

## Remaining gates and GO/NO-GO

An authorized privileged operator must perform a redacted comparison of the
four nonsecret environment fields, run the database checks above, and provide a
separately approved private HTTPS route to 18871. If credential reuse is desired,
the owner must separately approve copying/provisioning the OAuth client secret
and membership bot token without exposing them.

Until those gates are complete, and while no HTTPS route reaches 18871, the
decision is **NO-GO** for the first private functional test. The service must
remain disabled and inactive.
