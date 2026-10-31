# Discord staging PNG panel — review before Ubuntu installation

Prepared on `feature/v1.1.0`. No Ubuntu service was installed and no Discord
request was sent during development. The host's
`/opt/wlt-panel-runtime/update_panel.py` was not available in this checkout;
review it read only on Ubuntu before deployment. The repository renderer
`panel/renderer.py` is reused without modification.

## Contract and isolation

- The staging HTTP client sends `User-Agent: WoWLevelTracker-Staging/0.2.0`
  on both POST and PATCH. On Ubuntu, Discord returned HTTP 403 for the same
  bot token with urllib's default User-Agent and HTTP 200 with this explicit
  value. The staging POST of a PNG also returned 403. This header addresses
  the verified client difference; a live POST/PATCH still needs manual
  verification. The bot token, multipart body and permissions are unchanged.
- Only `/var/lib/wlt-oauth-staging/staging.db` is read (`mode=ro`). The
  existing enrollment schema is validated; no table is added or migrated.
- Only active registrations with `is_public=1` and matching original owner
  reach the PNG. Missing, null, unregistered and private rows are excluded;
  an invalid public row stops publication. The image contains name, class and
  level, not account IDs.
- Discord channel is fixed in source to `1566027274179055676`. The first
  successful create saves its returned message ID in
  `/var/lib/wlt-discord-staging-panel/message.json`; later runs PATCH only that
  ID. A first request with an uncertain result leaves `status=pending` and
  blocks automatic retries until a human reconciles the channel and state.
- This service never reads or writes the existing panel message/config/image,
  pilot database, or OAuth receiver configuration. Its own Unix user, source
  tree, state directory, unit and timer are separate. Existing services need
  no stop, restart or configuration change.
- `LoadCredential` reads the existing staging membership bot token from its
  root-owned source file. This exposes a private runtime copy only to this
  unit; no token is copied into Git or an environment file. The bot must be
  the author of the new message and have channel access plus Send Messages,
  Attach Files and Embed Links permissions in the test channel. Review that
  granting those permissions is acceptable for the same staging bot that
  performs membership checks. If not, provision a separate restricted bot
  credential through an approved secret path before installation.

## Ubuntu preflight — read only, no Discord send

Run on `nololinux-server` after reviewing the exact source revision. Stop on
any unexpected symlink, path collision, owner, schema, channel or bot identity.
Do not print token contents or database rows.

```sh
systemctl status wlt-oauth-staging.service --no-pager
systemctl status wlt-discord-overview.service wlt-discord-overview.timer --no-pager
sudo ls -ld /opt/wlt-panel-runtime /opt/wlt-level-tracker /var/lib/wlt-oauth-staging /etc/wlt-oauth-staging/credentials
sudo stat -c '%U:%G %a %n' /var/lib/wlt-oauth-staging/staging.db /etc/wlt-oauth-staging/credentials/membership-bot-token
sudo test ! -e /var/lib/wlt-discord-staging-panel
sudo test ! -e /opt/wlt-discord-staging-panel
sudo test ! -e /etc/systemd/system/wlt-discord-staging-panel.service
sudo test ! -e /etc/systemd/system/wlt-discord-staging-panel.timer
sudo sed -n '1,240p' /opt/wlt-panel-runtime/update_panel.py
sudo sed -n '1,240p' /opt/wlt-level-tracker/panel/renderer.py
```

Confirm the two existing panel files' design/behavior and that the test channel
belongs to the staging guild. Check that the staging bot can post and attach
files there, and that the private test character remains `is_public=0`.
Do not grant visibility solely to make the panel look populated; a blank panel
is the correct privacy-preserving result until a character opts in.

## Installation after separate approval

From a reviewed checkout on the Ubuntu host, install only this new source and
unit. The exact paths below are part of the unit contract. Do not overwrite
any existing `/opt` tree. Use Ubuntu's reviewed Python and install
`requirements-panel.txt` in the new venv. The Unix user must not own source,
credential or database files.

```sh
sudo useradd --system --home-dir /opt/wlt-discord-staging-panel --shell /usr/sbin/nologin wlt-discord-staging
sudo install -d -o root -g root -m 0755 /opt/wlt-discord-staging-panel
sudo install -d -o root -g root -m 0755 /opt/wlt-discord-staging-panel/panel /opt/wlt-discord-staging-panel/receiver
sudo install -o root -g root -m 0644 panel/staging_discord.py panel/renderer.py /opt/wlt-discord-staging-panel/panel/
sudo install -o root -g root -m 0644 receiver/enrollment.py receiver/isolated_receiver.py /opt/wlt-discord-staging-panel/receiver/
sudo python3 -m venv /opt/wlt-discord-staging-panel/.venv
sudo /opt/wlt-discord-staging-panel/.venv/bin/python -m pip install -r requirements-panel.txt
sudo chmod -R go-w /opt/wlt-discord-staging-panel
```

Before granting database access, inspect the SQLite journal mode and current
ACLs. Grant the panel user only search on the staging state directory and read
on the DB and any current `-wal`/`-shm` files. If the receiver recreates WAL
sidecars, arrange a reviewed narrow access mechanism and verify it remains
effective; do not make the directory or DB broadly readable. A
read-only SQLite open can need access to existing WAL/SHM files. Stop if this
cannot be made to work without giving the panel write access.

```sh
sudo getfacl /var/lib/wlt-oauth-staging /var/lib/wlt-oauth-staging/staging.db
sudo setfacl -m u:wlt-discord-staging:--x /var/lib/wlt-oauth-staging
sudo setfacl -m u:wlt-discord-staging:r-- /var/lib/wlt-oauth-staging/staging.db
```

Apply `setfacl -m u:wlt-discord-staging:r--` to **only** existing
`staging.db-wal` and `staging.db-shm` if present. Check the effective ACL with
`getfacl` after SQLite opens. If the receiver recreates these sidecars and
access fails, stop this install until a narrow read-only sharing mechanism is
reviewed. Verify
the intended access with a read-only local query as the panel user before
starting the unit. Never copy the database or use a writable SQLite URI.

```sh
sudo -u wlt-discord-staging /opt/wlt-discord-staging-panel/.venv/bin/python -c 'import sqlite3; p="file:/var/lib/wlt-oauth-staging/staging.db?mode=ro"; c=sqlite3.connect(p,uri=True); print(c.execute("select version from tracker_enrollment_schema").fetchone()); c.close()'
systemd-analyze verify deploy/staging/panel/wlt-discord-staging-panel.service deploy/staging/panel/wlt-discord-staging-panel.timer
sudo install -o root -g root -m 0644 deploy/staging/panel/wlt-discord-staging-panel.service /etc/systemd/system/wlt-discord-staging-panel.service
sudo install -o root -g root -m 0644 deploy/staging/panel/wlt-discord-staging-panel.timer /etc/systemd/system/wlt-discord-staging-panel.timer
sudo systemctl daemon-reload
```

`systemctl start wlt-discord-staging-panel.service` is the **first Discord
send** and must wait for the owner's review/approval. Then inspect the test
channel and `/var/lib/wlt-discord-staging-panel/message.json` without exposing
the bot token. Start the service a second time and confirm the **same**
message ID is edited. Only then enable the timer:

```sh
sudo systemctl start wlt-discord-staging-panel.service
sudo systemctl status wlt-discord-staging-panel.service --no-pager
sudo cat /var/lib/wlt-discord-staging-panel/message.json
sudo systemctl start wlt-discord-staging-panel.service
sudo systemctl enable --now wlt-discord-staging-panel.timer
```

If `message.json` says `pending`, stop the timer and inspect the channel for a
new message from this bot before doing anything else. If it exists, verify its
ID/channel and set `status=ready` plus that ID in the private JSON as the panel
user (mode 0600). If none exists, remove only the panel's `message.json` after
review and start once. Do not delete or edit other messages.

## Stop and remove

```sh
sudo systemctl disable --now wlt-discord-staging-panel.timer
sudo systemctl stop wlt-discord-staging-panel.service
sudo rm /etc/systemd/system/wlt-discord-staging-panel.timer /etc/systemd/system/wlt-discord-staging-panel.service
sudo systemctl daemon-reload
```

Keep the message and private state for audit/recovery. Once separately reviewed,
remove **only** `/opt/wlt-discord-staging-panel` and
`/var/lib/wlt-discord-staging-panel`, the dedicated account, and the narrow
ACL entries added above. Do not remove the staging database, bot credential,
OAuth service, existing panel files, or any existing Discord message.

## Acceptance status

Local synthetic tests verify privacy selection, same-message edit, first-post
uncertainty, channel pinning, and existing PNG renderer behavior. Ubuntu ACL,
systemd, actual bot permissions, first Discord post, subsequent edit and
comparison with the host panel are **BLOCKED — MANUAL VERIFICATION REQUIRED**
until the approved server test is performed.
