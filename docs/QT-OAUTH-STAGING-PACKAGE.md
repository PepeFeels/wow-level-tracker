# OAuth staging package 0.2.0

This ZIP is an offline development artifact for a separate Ubuntu OAuth
receiver. It is not an installer and must not be deployed without separate
approval. No production, pilot, old staging or GuildOS files are inputs.

## Contents and dependencies

`receiver/oauth_receiver.py` imports `receiver/enrollment.py`,
`receiver/isolated_receiver.py` and `receiver/membership.py`.
`tools/init_pilot_db.py` imports `receiver/enrollment.py`. These are the only
project Python modules required by the packaged entry points. Their remaining
imports are Python standard-library modules, including `sqlite3`, `http`,
`urllib`, `threading`, `secrets`, `hashlib`, `json` and `pathlib`. No PyPI
package, Qt module, Windows module, bot publisher or live profile is needed.
The package also contains the new systemd service and nonsecret environment
templates plus this document. It contains no database or credentials.

The code uses Python 3.10+ syntax. Local import, schema and service smoke
checks were run on Python 3.12.10. **Python 3.14.4 is not installed locally;
compatibility with that exact interpreter is unverified.** Before Ubuntu
deployment, run the same offline smoke with the host's Python 3.14.4 and
confirm that `sqlite3` is present. Do not download Python or dependencies as
part of this package verification. No third-party Python requirement file is
included because the runtime uses only the standard library.

## Integrity check before transfer or extraction

The ZIP contains `MANIFEST.json` with SHA-256 and size for every other ZIP
member. A manifest cannot contain its own stable hash; the separately
reported ZIP SHA-256 covers the manifest itself. Compare the ZIP hash with
the trusted build report, then verify every member against `MANIFEST.json`
before extracting. Reject extra members, linked paths, absolute paths and
parent traversal. The local build script performs this check and an offline
extracted-package smoke check. On Ubuntu, independently recheck the ZIP and
manifest before provisioning anything.

## Installation layout after separate approval

Extract the verified ZIP into a **new** root-owned
`/opt/wlt-oauth-staging` directory, preserving the paths inside the ZIP.
Do not overlay an existing checkout. Create a dedicated `wlt-oauth-staging`
system user and a separate `/var/lib/wlt-oauth-staging` directory owned by
that user, mode 0700. Create a local virtual environment from an approved
Python 3.14.4 interpreter at `/opt/wlt-oauth-staging/.venv`; no pip install is
required. The source tree and venv must not be writable by the service user.

The new database path is exactly
`/var/lib/wlt-oauth-staging/staging.db`. Initialize it **once** from the
package root, using the dedicated service user:

```sh
cd /opt/wlt-oauth-staging
sudo -u wlt-oauth-staging .venv/bin/python -B -m tools.init_pilot_db --path /var/lib/wlt-oauth-staging/staging.db
```

The initializer refuses an existing file. Never copy or migrate an old
receiver database. The service template references the same path and binds
only to `127.0.0.1:18869`.

Create `/etc/wlt-oauth-staging/receiver.env` from
`deploy/staging/oauth/receiver.env.example` with approved nonsecret IDs,
HTTPS origin and exact `/oauth/callback` URL. Store the separate Discord app
secret and membership bot token as root-owned, mode 0600 files under
`/etc/wlt-oauth-staging/credentials/`, named `oauth-client-secret` and
`membership-bot-token`. Each file must contain one ASCII value with no
whitespace or newline. The unit delivers them through `LoadCredential=`;
neither secret belongs in the environment file or command line.

After checking the host's ports, existing services and Tailscale route, use
`systemd-analyze verify` on
`deploy/staging/oauth/wlt-oauth-staging.service`. Install **only** that unit
as `/etc/systemd/system/wlt-oauth-staging.service`, then start it only after
approval. The proposed private HTTPS origin is
`https://<approved-staging-tailnet-host>:10000` and the callback is that
origin plus `/oauth/callback`. Port 10000 and a valid certificate are not
verified by this package. Do not open firewall ports or change existing
services. The full ordered installation, verification and staging-only
rollback plan is in `docs/QT-OAUTH-STAGING-PREP.md` in the repository.

## Offline acceptance on Python 3.14.4

Before service installation, in a temporary extracted copy with no network:

```sh
python3.14 -B -c "import receiver.oauth_receiver, receiver.enrollment, receiver.isolated_receiver, receiver.membership, tools.init_pilot_db, sqlite3; print('offline imports OK')"
test_dir=$(mktemp -d)
python3.14 -B -m tools.init_pilot_db --path "$test_dir/synthetic.db"
```

The smoke uses a new disposable path. The earlier `/var/lib/wlt-oauth-staging`
command is the **one-time** real DB initialization step after approval. Never
run a smoke check against a live database.
