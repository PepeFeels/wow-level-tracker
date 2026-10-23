# Staging operations — NOT approved for deployment

The staging systemd template in deploy/staging runs the isolated test receiver only.
It is **not** the production API, not a Discord bot and not an internet-facing service.

## Before enabling
1. Confirm SSH/admin access and backup/rollback access without changing existing UFW or SSH rules.
2. Create a dedicated unprivileged service account and separate /opt, /etc and /var/lib directories.
3. Install reviewed code in /opt/wowtracker-staging and Python dependencies in its venv.
4. Initialize a disposable database using receiver.isolated_receiver.init_test_db; do not point it at guild_levels.db.
5. Create /etc/wowtracker-staging/receiver.env from the example with mode 0600.
6. Review the service hardening with systemd-analyze security and verify the exact interpreter path.
7. Test locally against 127.0.0.1:8768. Never forward port 8768 from the router.
8. Only after explicit approval, install the service file and enable it.

## Verification and recovery
- Verify the process runs as wowtracker-staging and listens only on loopback.
- Check systemctl status and journalctl with token-safe logging.
- For recovery, stop staging, restore the disposable database from a tested SQLite backup, and restart staging.
- Never restart or replace the existing live receiver, bot or countdown service as part of staging.
- This is a template; no host command has been executed.
