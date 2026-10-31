"""Exact product-only addon transactions. No game/SavedVariables migration.

The caller supplies a manifest whose digest is pinned in trusted application code.
An arbitrary adjacent manifest, a checksum alone or an ownership marker alone is
never trusted. Remote signing/trust provisioning is a separate release gate.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile

from wow_detection import ordinary_path, validate_installation

FILES = ('GuildLevelTracker.toc', 'Tracker.lua')
MARKER = '.wlt-owner.json'
MAX_FILE = 1_048_576
MAX_MANIFEST = 16_384


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_regular(path, maximum=MAX_FILE):
    path = Path(path)
    if not ordinary_path(path) or not path.is_file():
        raise ValueError('Regular unlinked product file required')
    with path.open('rb') as stream:
        data = stream.read(maximum + 1)
    if len(data) > maximum:
        raise ValueError('Product file exceeds size limit')
    return data


def trusted_manifest(raw, expected_digest):
    if (not isinstance(raw, bytes) or len(raw) > MAX_MANIFEST or
            not isinstance(expected_digest, str) or len(expected_digest) != 64 or
            digest(raw) != expected_digest):
        raise ValueError('Manifest does not match the application trust pin')
    value = json.loads(raw)
    if (not isinstance(value, dict) or set(value) != {'product', 'version', 'files'} or
            value['product'] != 'GuildLevelTracker' or
            not isinstance(value['version'], str) or not value['version'] or
            not isinstance(value['files'], dict) or set(value['files']) != set(FILES)):
        raise ValueError('Invalid product manifest allowlist')
    for proof in value['files'].values():
        if (not isinstance(proof, str) or len(proof) != 64 or
                any(c not in '0123456789abcdef' for c in proof)):
            raise ValueError('Invalid product digest')
    return value


def atomic_write(path, data):
    path = Path(path)
    if not ordinary_path(path) or (path.exists() and not path.is_file()):
        raise ValueError('Linked or non-file destination refused')
    fd, temporary = tempfile.mkstemp(prefix='.wlt-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if not ordinary_path(path):
            raise ValueError('Destination redirected during transaction')
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


class AddonManager:
    def __init__(self, game_root, manifest_bytes, manifest_pin):
        self.installation = validate_installation(game_root)
        self.target = self.installation.addons / 'GuildLevelTracker'
        self.raw = manifest_bytes
        self.manifest = trusted_manifest(manifest_bytes, manifest_pin)

    def check_path(self):
        # Revalidate every ancestor and every exact managed destination each time.
        validate_installation(self.installation.root)
        if not ordinary_path(self.target):
            raise ValueError('Linked addon destination refused')
        for name in (*FILES, MARKER):
            path = self.target / name
            if not ordinary_path(path) or (path.exists() and not path.is_file()):
                raise ValueError('Linked or foreign addon payload refused')
        if self.target.exists() and not self.target.is_dir():
            raise ValueError('Addon directory required')

    def owned(self, known_manifests):
        """All known manifests must come from trusted compiled application data."""
        self.check_path()
        if not self.target.exists():
            return False
        try:
            marker = read_regular(self.target / MARKER, MAX_MANIFEST)
        except (ValueError, OSError):
            return False
        for raw, pin in known_manifests:
            manifest = trusted_manifest(raw, pin)
            if marker == raw and all(
                    digest(read_regular(self.target / name)) == manifest['files'][name]
                    for name in FILES):
                return True
        return False

    def install(self, payload, *, known_manifests=()):
        """Fresh install or verified unchanged upgrade. Unknown files are refused.

        No override accepts an unknown destination: approval is not ownership
        evidence. A failed rollback keeps a durable backup and raises explicitly.
        """
        self.check_path()
        data = {name: read_regular(Path(payload) / name) for name in FILES}
        if any(digest(data[name]) != self.manifest['files'][name] for name in FILES):
            raise ValueError('Addon payload checksum mismatch')
        if self.target.exists() and not self.owned((*known_manifests, (self.raw, digest(self.raw)))):
            raise ValueError('Unknown or modified addon: no files changed; owner review required')
        # Never enumerate, recurse into, replace or delete AddOns or foreign addons.
        self.target.parent.mkdir(parents=True, exist_ok=True)
        self.check_path()
        fresh = not self.target.exists()
        before = {} if fresh else {name: read_regular(self.target / name)
                                 for name in (*FILES, MARKER)}
        self.target.mkdir(exist_ok=True)
        # Keep backups beside our own addon only; do not reuse an existing folder.
        backup = Path(tempfile.mkdtemp(prefix='.wlt-backup-', dir=self.target.parent))
        os.chmod(backup, 0o700)
        for name, content in before.items():
            atomic_write(backup / name, content)
        changed = []
        try:
            for name in (*FILES, MARKER):
                self.check_path()
                current = self.target / name
                if name in before:
                    if read_regular(current) != before[name]:
                        raise OSError('Addon changed before replacement')
                elif current.exists():
                    raise OSError('Unknown file appeared before installation')
                content = self.raw if name == MARKER else data[name]
                atomic_write(self.target / name, content)
                changed.append(name)
                if read_regular(self.target / name) != content:
                    raise OSError('Addon verification failed')
        except Exception as failure:
            try:
                for name in reversed(changed):
                    self.check_path()
                    installed = self.raw if name == MARKER else data[name]
                    if read_regular(self.target / name) != installed:
                        raise OSError('Changed file preserved during rollback')
                    if name in before:
                        atomic_write(self.target / name, before[name])
                    else:
                        (self.target / name).unlink()
                if fresh:
                    self.target.rmdir()  # Empty only; never recursive.
            except Exception as rollback:
                raise RuntimeError('Rollback incomplete; retain product backup at ' + str(backup)) from rollback
            raise OSError('Addon transaction rolled back; backup at ' + str(backup)) from failure
        return {'state': 'files-installed', 'game_loaded': False, 'backup': str(backup)}

    def preflight_uninstall(self, *, known_manifests=()):
        """Read-only ownership and path check before a confirmed removal."""
        if not self.owned((*known_manifests, (self.raw, digest(self.raw)))):
            raise ValueError('Unknown or modified addon preserved')

    def uninstall(self, *, known_manifests=(), confirmed=False):
        if not confirmed:
            raise ValueError('Separate addon removal confirmation required')
        self.preflight_uninstall(known_manifests=known_manifests)
        # Back up before any removal, and restore previous removals on a lock/error.
        before = {name: read_regular(self.target / name) for name in (*FILES, MARKER)}
        backup = Path(tempfile.mkdtemp(prefix='.wlt-backup-', dir=self.target.parent))
        os.chmod(backup, 0o700)
        for name, content in before.items():
            atomic_write(backup / name, content)
        removed = []
        try:
            for name in (*FILES, MARKER):
                self.check_path()
                if read_regular(self.target / name) != before[name]:
                    raise ValueError('Addon changed during removal')
                (self.target / name).unlink()
                removed.append(name)
        except Exception as failure:
            try:
                for name in removed:
                    self.check_path()
                    if (self.target / name).exists():
                        raise OSError('Unknown file appeared during removal rollback')
                    atomic_write(self.target / name, before[name])
            except Exception as rollback:
                raise RuntimeError('Removal rollback incomplete; backup at ' + str(backup)) from rollback
            raise OSError('Addon removal rolled back; backup at ' + str(backup)) from failure
        try:
            self.target.rmdir()  # Unknown extra files remain untouched.
        except OSError:
            pass
        return {'state': 'removed', 'backup': str(backup)}
