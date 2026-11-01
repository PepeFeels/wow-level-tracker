# Isolated pilot server installation and operation

This guide describes a dedicated pilot only. It does not configure or restart countdown, GuildOS, PROD, staging, Discord bots, Tailscale ACLs, router ports or Funnel. Review and approve every Discord, Tailscale, filesystem and service change before applying it.

## Components and network boundary

- `wlt-oauth-receiver.service` binds only to `127.0.0.1:18868` and uses its own Phase 1 SQLite database.
- Tailscale Serve may terminate HTTPS at `https://<approved-tailnet-device>:8443` and proxy to `http://127.0.0.1:18868`. Confirm the current Serve configuration first. Never use Funnel or public router/firewall ports.
- Windows and its default browser must be connected to the same tailnet and permitted by existing tailnet ACLs. Restrict access to the intended Windows device. Receiver allowlisting is a second layer, not a substitute for network ACLs.
- Tailscale HTTPS needs MagicDNS and HTTPS certificates enabled. Enabling certificates publishes the device and tailnet name in public certificate-transparency logs; obtain approval before enabling.

## Discord application setup

Use a new test application separate from existing bots/apps. Register exactly:

`https://<approved-tailnet-device>:8443/oauth/callback`

The user OAuth flow requests only `identify`. Keep the application client secret on the receiver. Its separate bot credential verifies individual guild membership server-side; add that dedicated bot to guild `1549012880215638086` with no moderation/channel permissions. Do not enable member-listing intents unless separately required.

Guild level output uses a dedicated Discord webhook, not an existing bot. Create it only in the approved overview channel. The person creating a webhook needs Discord's Manage Webhooks permission, but the webhook itself cannot manage the server. The webhook URL is a secret.

## Installation and database

1. Provision a dedicated unprivileged `wlt-pilot` account and `/opt/wlt-level-tracker` checkout from the reviewed development source. Create an isolated Python virtual environment and install only the reviewed locked receiver/panel dependencies. Do not install globally.
2. Create a new empty pilot database once:

   ```sh
   sudo -u wlt-pilot /opt/wlt-level-tracker/.venv/bin/python -B /opt/wlt-level-tracker/tools/init_pilot_db.py --path /var/lib/wlt-level-tracker/pilot.db
   ```

   The initializer refuses an existing path. It does not migrate a database. Use only synthetic character records until real-character ownership and privacy policies are approved.
3. Create `/etc/wlt-level-tracker/receiver.env` owned by root, mode `0600`. Set:

   ```text
   WLT_DISCORD_CLIENT_ID=<test application ID>
   WLT_DISCORD_GUILD_ID=1549012880215638086
   WLT_RECEIVER_ORIGIN=https://<approved-tailnet-device>:8443
   WLT_DISCORD_REDIRECT_URI=https://<approved-tailnet-device>:8443/oauth/callback
   ```

   Store the OAuth client secret and bot token separately in root-owned mode-`0600` files:
   `/etc/wlt-level-tracker/credentials/oauth-client-secret` and
   `/etc/wlt-level-tracker/credentials/membership-bot-token`. The unit's
   `LoadCredential=` entries expose them through systemd's private
   `CREDENTIALS_DIRECTORY`; never place either secret in `receiver.env`, Git,
   Windows, SavedVariables, logs or packages. Authorization is based on live
   server-side membership in guild `1549012880215638086`; no user-ID allowlist is
   used. The Guild ID, origin and redirect are configuration, not credentials.
4. Install the dedicated unit from `deploy/pilot/wlt-oauth-receiver.service` only after reviewing its paths and account. Enable/start only `wlt-oauth-receiver.service`; no existing service is involved.
5. After verifying current Serve state and tailnet ACL, configure one approved HTTPS Serve route on port 8443 targeting `http://127.0.0.1:18868`. Verify the exact Host header and certificate from the Windows tailnet device before OAuth. Do not add firewall/router rules.

## Discord overview publisher

Set `/etc/wlt-level-tracker/publisher.env` root-owned mode `0600` with:

```text
WLT_PILOT_DATABASE=/var/lib/wlt-level-tracker/pilot.db
WLT_DISCORD_WEBHOOK_URL=<dedicated channel webhook URL>
WLT_DISCORD_OVERVIEW_MESSAGE_ID=<optional message ID after the first publish>
```

Install `deploy/pilot/wlt-discord-overview.service`. Run it manually after approving the first post. The first execution creates a Discord message and prints its non-secret message ID; store that ID in the private publisher environment. Then install `deploy/pilot/wlt-discord-overview.timer` and enable only that timer; it refreshes the same message every five minutes. Stop and disable the timer to pause publication. The publisher selects only active, explicitly opted-in characters and emits only name, class and level. It refuses more than 25 characters rather than truncating. No webhook secret is logged.

The Windows owner must explicitly opt a character into the overview. Opt-out is available even during a Discord membership outage. Enrollment is private by default. This output is a simple level listing; it does not update or touch any existing bot.

## Logs and operations

- Status: `systemctl status wlt-oauth-receiver.service`
- Receiver logs: `journalctl -u wlt-oauth-receiver.service --since today`
- Restart the isolated receiver only after reviewing the change: `systemctl restart wlt-oauth-receiver.service`. A restart invalidates in-memory browser logins/sessions; SQLite registrations and token hashes persist.
- Publish/update the overview: `systemctl start wlt-discord-overview.service`; inspect its journal. Timer status: `systemctl status wlt-discord-overview.timer` and timer logs remain attached to the service unit. The publisher does not retry ambiguous webhook failures.
- Back up the pilot database using SQLite's online backup API while preserving owner-only permissions. Do not copy tokens or credentials into logs or support reports.

The receiver is intentionally single-process. Do not add workers or a load balancer. Membership failures deny enrollment, rotation and updates; they do not prove departure. A confirmed departure hides opted-in characters and revokes their character tokens. Rejoining requires fresh sign-in and token rotation.

## Rollback

1. Stop and disable only `wlt-oauth-receiver.service`; stop and disable `wlt-discord-overview.timer` if enabled.
2. Remove only the dedicated pilot Serve route after checking `tailscale serve status` (for the route above, the Tailscale CLI supports turning off the selected HTTPS port). Do not use a broad reset if other routes exist.
3. Revoke the dedicated test application's client secret and bot token; remove only that test bot/webhook from the guild/channel if approved.
4. Preserve the pilot database and a restricted backup for review. Do not delete registrations or reuse the database for PROD/staging.

No service, Discord application, webhook, Tailscale route, certificate setting, database or credential was created by preparing this repository guide.
