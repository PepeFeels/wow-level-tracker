# Isolated OAuth staging v2 — prepared, not deployed

This archive is a source package for a new receiver on `127.0.0.1:18871`.
It must not reuse or modify the receiver on 18870, any pilot service/database,
Tailscale, Home Assistant, GuildOS or an existing systemd unit. No secret,
database, backup or user profile is included.

## Fixed v2 boundary

| Resource | Staging v2 value |
| --- | --- |
| Listener | `127.0.0.1:18871` |
| Unit | `wlt-oauth-staging-v2.service` |
| User/group | `wlt-oauth-staging-v2` |
| Code | `/opt/wlt-oauth-staging-v2` |
| Data | `/var/lib/wlt-oauth-staging-v2/staging.db` |
| Nonsecret config | `/etc/wlt-oauth-staging-v2/receiver.env` |
| Credentials | `/etc/wlt-oauth-staging-v2/credentials/` |

The unit uses `ProtectSystem=strict`, makes only the v2 data directory
writable, and explicitly hides `/opt/wlt-oauth-staging`,
`/var/lib/wlt-oauth-staging`, `/opt/wlt-level-tracker` and
`/var/lib/wlt-level-tracker`. The database initializer has no command-line path
option: its operational entry point can create only the fixed v2 database and
refuses an existing file or redirected parent directory.

## Read-only preflight — no approval-dependent mutation

Run these only after an approved transfer of the ZIP and `SHA256SUMS.txt`, but
before extraction into `/opt` or any server mutation:

```sh
sha256sum wlt-oauth-staging-v2-v0.2.0.zip
cat SHA256SUMS.txt
unzip -Z1 wlt-oauth-staging-v2-v0.2.0.zip
python3 -B - <<'PY'
import hashlib, json, zipfile
p = 'wlt-oauth-staging-v2-v0.2.0.zip'
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    manifest = json.loads(z.read('MANIFEST.json'))
    assert set(z.namelist()) == set(manifest['files']) | {'MANIFEST.json'}
    for name, item in manifest['files'].items():
        data = z.read(name)
        assert len(data) == item['bytes']
        assert hashlib.sha256(data).hexdigest() == item['sha256']
print('manifest OK')
PY
systemctl status wlt-oauth-staging-v2.service --no-pager
systemctl cat wlt-oauth-staging.service wlt-oauth-receiver.service
ss -ltnp | grep -E ':(18870|18871)\\b'
getent passwd wlt-oauth-staging-v2
test ! -e /opt/wlt-oauth-staging-v2
test ! -e /var/lib/wlt-oauth-staging-v2
test ! -e /etc/wlt-oauth-staging-v2
test ! -e /etc/systemd/system/wlt-oauth-staging-v2.service
namei -l /opt/wlt-oauth-staging-v2
namei -l /var/lib/wlt-oauth-staging-v2
```

Expected absent resources may make `status`, `getent`, `test` or `namei` return
nonzero. Stop if port 18871 is occupied, a v2 resource unexpectedly exists, a
path is redirected, the archive hash differs, or the member list differs from
the manifest. Do not read, hash, query or copy any existing database.

## Commands requiring explicit operator approval

Every command in this section changes the Ubuntu host. None has been run.
Recheck the preflight immediately before approval and execution.

```sh
sudo useradd --system --home-dir /opt/wlt-oauth-staging-v2 --shell /usr/sbin/nologin wlt-oauth-staging-v2
sudo install -d -o root -g root -m 0755 /opt/wlt-oauth-staging-v2
sudo install -d -o wlt-oauth-staging-v2 -g wlt-oauth-staging-v2 -m 0700 /var/lib/wlt-oauth-staging-v2
sudo install -d -o root -g root -m 0700 /etc/wlt-oauth-staging-v2/credentials
sudo unzip -q wlt-oauth-staging-v2-v0.2.0.zip -d /opt/wlt-oauth-staging-v2
sudo chown -R root:root /opt/wlt-oauth-staging-v2
sudo find /opt/wlt-oauth-staging-v2 -type d -exec chmod 0755 {} +
sudo find /opt/wlt-oauth-staging-v2 -type f -exec chmod 0644 {} +
cd /opt/wlt-oauth-staging-v2
sudo install -o root -g root -m 0600 deploy/staging/oauth-v2/receiver.env.example /etc/wlt-oauth-staging-v2/receiver.env
sudoedit /etc/wlt-oauth-staging-v2/receiver.env
sudo bash -c 'umask 077; IFS= read -r -s -p "Enter OAuth credential: " value; printf %s "$value" > /etc/wlt-oauth-staging-v2/credentials/oauth-client-secret; unset value'
sudo bash -c 'umask 077; IFS= read -r -s -p "Enter membership credential: " value; printf %s "$value" > /etc/wlt-oauth-staging-v2/credentials/membership-bot-token; unset value'
sudo python3.14 -m venv /opt/wlt-oauth-staging-v2/.venv
sudo -u wlt-oauth-staging-v2 /opt/wlt-oauth-staging-v2/.venv/bin/python -B -m tools.init_oauth_staging_v2_db
systemd-analyze verify deploy/staging/oauth-v2/wlt-oauth-staging-v2.service
sudo install -o root -g root -m 0644 deploy/staging/oauth-v2/wlt-oauth-staging-v2.service /etc/systemd/system/wlt-oauth-staging-v2.service
sudo systemctl daemon-reload
sudo systemctl start wlt-oauth-staging-v2.service
```

Run the commands initially from the directory containing the verified archive.
The source remains root-owned and not writable by the service user. Edit only the
placeholder identifiers in `receiver.env`. The two interactive credential
commands do not echo values or place them in shell history; use them only when
the operator has the approved values. They create root-owned files under a
mode-0700 directory with no trailing newline. Never paste a secret into the
command itself, journal, environment file or evidence.

Do not enable the unit at boot during initial staging. Do not create or change a
Tailscale Serve/Funnel route under this plan. A distinct HTTPS origin, Discord
application and exact callback remain external approval gates.

## Post-start verification

These commands read v2 state and nonsecret metadata only:

```sh
systemctl show wlt-oauth-staging-v2.service -p User -p Group -p WorkingDirectory -p StateDirectory -p LoadCredential -p ExecStart -p ProtectSystem -p ReadOnlyPaths -p ReadWritePaths -p InaccessiblePaths
systemctl is-active wlt-oauth-staging-v2.service
ss -ltnp | grep -E ':18871\\b'
stat -c '%U:%G %a %n' /var/lib/wlt-oauth-staging-v2 /var/lib/wlt-oauth-staging-v2/staging.db
sqlite3 -readonly /var/lib/wlt-oauth-staging-v2/staging.db 'PRAGMA query_only=ON; PRAGMA quick_check;'
journalctl -u wlt-oauth-staging-v2.service --since today --no-pager
```

Never print credential contents, OAuth codes, tokens or user records.

## Rollback requiring explicit approval

Rollback changes only v2 service state and preserves all v2 data and evidence:

```sh
sudo systemctl stop wlt-oauth-staging-v2.service
sudo systemctl disable wlt-oauth-staging-v2.service
systemctl is-active wlt-oauth-staging-v2.service
ss -ltnp | grep -E ':18871\\b'
```

Do not delete the unit, account, source, credentials, database or logs during
incident rollback. Do not address any existing service, database, route,
Home Assistant resource or GuildOS path.
