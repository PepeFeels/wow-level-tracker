# Qt OAuth staging: prepared topology, not deployed

Prepared on `feature/v1.1.0` on 2026-10-30. This document and the templates in
`deploy/staging/oauth/` are local artifacts. No Ubuntu, Discord, Tailscale,
Windows test account, game installation or production service was changed.
Execution of the commands below requires a separate deployment approval.

## Exact receiver contract

`receiver/oauth_receiver.py` obtains the Discord application ID, guild ID,
origin, callback and one allowed user ID from the environment. It obtains
**two and only two secrets** from `CREDENTIALS_DIRECTORY`:

| `LoadCredential` name | Purpose | Source path on Ubuntu |
| --- | --- | --- |
| `oauth-client-secret` | Secret of the separate staging Discord OAuth application | `/etc/wlt-oauth-staging/credentials/oauth-client-secret` |
| `membership-bot-token` | Token of a dedicated bot with access to the approved test guild | `/etc/wlt-oauth-staging/credentials/membership-bot-token` |

The receiver requires an absolute, real credential directory and regular,
non-symlink files. Each file must contain exactly one nonempty ASCII value,
characters 33 through 126 inclusive, with **no spaces, tabs or newline**.
Systemd exposes copies under its private runtime `CREDENTIALS_DIRECTORY` via
the two `LoadCredential=` entries. The source files must be root owned,
restricted to root, and outside the service account's writable directories.
Do not put either value in `receiver.env`, a command line, Git, the EXE, a
support report or a journal entry. Existing pilot documentation that names
`WLT_DISCORD_CLIENT_SECRET` and `WLT_DISCORD_BOT_TOKEN` as environment variables
is stale for this receiver entry point; it is not changed by this plan.

The receiver accepts `WLT_DISCORD_CLIENT_ID` and `WLT_DISCORD_GUILD_ID` as
canonical numeric IDs. `WLT_ALLOWED_DISCORD_USER_IDS` must contain exactly one
canonical numeric Discord user ID. Wildcards, multiple users and an absent
allowlist are rejected. The OAuth scopes are `identify guilds.members.read`.
The bot credential is used for membership checking; it should have no
moderation or channel permissions.

## Isolated filesystem and network layout

| Item | Proposed value |
| --- | --- |
| Unit | `wlt-oauth-staging.service` |
| Dedicated Unix user/group | `wlt-oauth-staging` |
| Reviewed source and venv | `/opt/wlt-oauth-staging`, `/opt/wlt-oauth-staging/.venv` |
| Nonsecret configuration | `/etc/wlt-oauth-staging/receiver.env` |
| Secret source directory | `/etc/wlt-oauth-staging/credentials/` |
| SQLite state directory and DB | `/var/lib/wlt-oauth-staging/`, `/var/lib/wlt-oauth-staging/staging.db` |
| Local listener | `127.0.0.1:18869` |
| Proposed private HTTPS origin | `https://<approved-staging-tailnet-host>:10000` |
| Exact OAuth redirect | `https://<approved-staging-tailnet-host>:10000/oauth/callback` |

The listener address is hardcoded to loopback in `oauth_receiver.main()`; the
unit provides port 18869. This differs from the existing pilot template's
18868 and old staging template's 8768. Port availability on the actual host
has **not** been checked. Do not deploy if 18869 or HTTPS port 10000 is in use.
The staging service must use its own process, SQLite file, user, venv,
environment file, credential files and writable state directory. Never point
any of these to the pilot, old staging or production paths. No migration or
copy of an existing database is permitted. SQLite journal/WAL files remain
inside the dedicated staging state directory.

Use a private Tailscale Serve HTTPS route on port 10000 to forward only to
`http://127.0.0.1:18869`, after verifying the installed Tailscale CLI supports
that port and that its current configuration has no collision. Keep Funnel
off; do not open firewall or router ports. The hostname must be the approved
tailnet DNS name covered by a valid certificate, and the Windows test browser
must trust it. MagicDNS/certificate settings and tailnet ACLs require separate
approval. Certificate issuance may publish the device and tailnet name in
certificate-transparency logs. `WLT_RECEIVER_ORIGIN` must be the exact HTTPS
origin above, without a trailing slash; `WLT_DISCORD_REDIRECT_URI` must equal
that origin plus `/oauth/callback` and match the Discord application's
registered redirect exactly. No `--loopback-test` is used in staging.

## Separate Discord application

After approval, create a **new** Discord OAuth application for this staging
receiver. Record its numeric client ID in the nonsecret environment file and
place its client secret only in the `oauth-client-secret` source file. Register
the exact HTTPS redirect above. Configure the approved disposable test guild,
one allowed test user ID, and a distinct membership bot credential in the
second source file. Adding a bot or changing a guild is outside this local
preparation and requires its own authorization. Do not edit an existing
Discord application, bot, guild or receiver API contract.

## Future installation order (not executed)

1. On the Ubuntu host, inspect before changing anything:

   ```sh
   systemctl status wlt-oauth-receiver.service wow-tracker-staging.service --no-pager
   ss -ltnp
   tailscale serve status
   tailscale serve --help
   getent passwd wlt-oauth-staging
   test ! -e /var/lib/wlt-oauth-staging/staging.db
   ```

   Confirm 18869 and private HTTPS 10000 are free, the chosen hostname and
   certificate plan are approved, and no path redirects through a symlink.
   Stop on a collision. Preserve the existing Serve configuration for exact
   route rollback; never use `tailscale serve reset`.

2. Provision only the new unprivileged service account and dedicated paths.
   Review the source revision and transfer it to `/opt/wlt-oauth-staging` by
   the approved deployment method. Create its private venv with reviewed
   dependencies. Example directory commands, after confirming none exists:

   ```sh
   sudo useradd --system --home-dir /opt/wlt-oauth-staging --shell /usr/sbin/nologin wlt-oauth-staging
   sudo install -d -o wlt-oauth-staging -g wlt-oauth-staging -m 0700 /var/lib/wlt-oauth-staging
   sudo install -d -o root -g root -m 0700 /etc/wlt-oauth-staging/credentials
   ```

   `/opt/wlt-oauth-staging` must not be writable by the service account after
   installation. Do not copy existing receiver databases, profiles or secrets.

3. Populate `/etc/wlt-oauth-staging/receiver.env` from
   `deploy/staging/oauth/receiver.env.example` with approved **nonsecret**
   identifiers. Keep it root owned, mode 0600. Provision both credential
   files from the approved secret store without printing their contents;
   make each root owned, mode 0600, and verify the one-line ASCII format
   through a non-echoing check. No secret literal belongs in shell history.

4. Initialize the new empty database once from the reviewed source root:

   ```sh
   cd /opt/wlt-oauth-staging
   sudo -u wlt-oauth-staging .venv/bin/python -B -m tools.init_pilot_db --path /var/lib/wlt-oauth-staging/staging.db
   ```

   The initializer refuses an existing path. Its `pilot` wording is generic
   to the empty isolated OAuth schema; it does not select the pilot DB.

5. Check the unit before installing it, then install only the new unit:

   ```sh
   systemd-analyze verify deploy/staging/oauth/wlt-oauth-staging.service
   sudo install -o root -g root -m 0644 deploy/staging/oauth/wlt-oauth-staging.service /etc/systemd/system/wlt-oauth-staging.service
   sudo systemctl daemon-reload
   sudo systemctl start wlt-oauth-staging.service
   ```

   Run these from the reviewed source directory. Do not enable at boot until
   the staged receiver and rollback have passed review. The unit reads
   credentials through `LoadCredential=`; do not use environment secrets.

6. Verify the listener, credentials delivery and SQLite isolation locally.
   Then, only after separate network approval and checking Serve syntax for
   the installed version, add **one** private route for HTTPS port 10000 to
   `http://127.0.0.1:18869`. If the installed CLI confirms this syntax and
   port support, the proposed route command is:

   ```sh
   sudo tailscale serve --bg --https=10000 http://127.0.0.1:18869
   ```

   Register the same callback in the separate Discord application. Never
   alter the pilot's HTTPS 8443 route.

7. Rebuild a distinct Qt development candidate that contains the staging
   launch guard below. On the separate standard Windows test profile or VM,
   start it with the explicit staging origin while the network is isolated;
   verify the displayed origin and profile before permitting staging traffic.

## Verification after future approval

These are **planned commands**, not recorded test results:

```sh
systemctl cat wlt-oauth-staging.service
systemctl show wlt-oauth-staging.service -p User -p Group -p WorkingDirectory -p StateDirectory -p LoadCredential -p ExecStart
systemctl is-active wlt-oauth-staging.service
ss -ltnp
stat -c '%U %G %a %n' /etc/wlt-oauth-staging/receiver.env /etc/wlt-oauth-staging/credentials /var/lib/wlt-oauth-staging/staging.db
sqlite3 /var/lib/wlt-oauth-staging/staging.db 'PRAGMA quick_check;'
tailscale serve status
journalctl -u wlt-oauth-staging.service --since today --no-pager
```

Check only status and known nonsecret metadata in evidence. Never print
credential files, session data, OAuth codes or tokens. `ss` must show the
receiver only on `127.0.0.1:18869`; the TLS route must target only that
listener. Check a valid HTTPS certificate and the exact callback from the
disposable Windows test identity before any login. Confirm the production
receiver and old staging service remain untouched. Real OAuth and sync are
**BLOCKED — MANUAL VERIFICATION REQUIRED** until staging resources and
approval exist.

## Windows staging client boundary

`windows/qt_client.py --staging-receiver
https://<approved-staging-tailnet-host>:10000` requires an explicit HTTPS
origin and the signed-in user's `LOCALAPPDATA`. It uses
`WoWForeverLevelTracker-Staging` as a separate profile root, rejects the
built-in production receiver both at startup and via **Edit private
receiver**, and disables Windows autostart in staging mode. Construction
does not make a network request. Start it under a separate standard Windows
account or disposable VM with synthetic files. Do not copy an existing
product profile or DPAPI credentials. The phase 3.1 frozen EXE predates this
guard and **must not be used for staging network tests**; a new candidate
and offline smoke are required later. The ordinary client mode retains its
existing behavior for the product.

## Rollback after future deployment (staging only)

First isolate test clients from the staging route. Compare `tailscale serve
status` with the pre-change snapshot; remove **only** the new port 10000 route
using the syntax validated for that host. The expected command, if supported
by that installed CLI, is `sudo tailscale serve --https=10000 off`. Do not
reset all Serve routes.
Then:

```sh
sudo systemctl stop wlt-oauth-staging.service
sudo systemctl disable wlt-oauth-staging.service
systemctl is-active wlt-oauth-staging.service
ss -ltnp
tailscale serve status
```

Preserve the staging DB, restricted credentials and logs for review. Do not
delete data or remove the dedicated account as part of an incident rollback.
Do not touch production, pilot, old staging, GuildOS or any game files.
