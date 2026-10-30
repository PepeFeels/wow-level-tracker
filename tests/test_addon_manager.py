"""Only temporary synthetic games. Never read or modify a real installation."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
import addon_manager as a


class AddonTransactions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.game = self.root / 'game'
        (self.game / 'Data').mkdir(parents=True)
        (self.game / 'Wow.exe').write_bytes(b'MZsynthetic')
        self.payload = self.root / 'payload'
        self.payload.mkdir()
        self.foreign = self.game / 'Interface/AddOns/UnrelatedAddon/keep.txt'
        self.foreign.parent.mkdir(parents=True)
        self.foreign.write_bytes(b'synthetic foreign addon')
        self.saved = self.game / 'WTF/Account/Synthetic/SavedVariables/GuildLevelTracker.lua'
        self.saved.parent.mkdir(parents=True)
        self.saved.write_bytes(b'synthetic private game data')
        self.manifest = self.release('1')
        self.manager = a.AddonManager(self.game, self.manifest, a.digest(self.manifest))
        self.addCleanup(self.preserved)

    def preserved(self):
        self.assertEqual(self.foreign.read_bytes(), b'synthetic foreign addon')
        self.assertEqual(self.saved.read_bytes(), b'synthetic private game data')

    def release(self, version):
        for name in a.FILES:
            (self.payload / name).write_text('synthetic ' + name + version)
        return json.dumps({'product': 'GuildLevelTracker', 'version': version,
                           'files': {n: a.digest((self.payload / n).read_bytes()) for n in a.FILES}},
                          sort_keys=True).encode()

    def test_fresh_install_verified_update_and_confirmed_uninstall_preserve_foreign_data(self):
        result = self.manager.install(self.payload)
        self.assertEqual(result['state'], 'files-installed')
        self.assertFalse(result['game_loaded'])
        original = (self.manager.target / 'Tracker.lua').read_bytes()
        next_manifest = self.release('2')
        newer = a.AddonManager(self.game, next_manifest, a.digest(next_manifest))
        result = newer.install(self.payload, known_manifests=((self.manifest, a.digest(self.manifest)),))
        self.assertEqual((Path(result['backup']) / 'Tracker.lua').read_bytes(), original)
        extra = newer.target / 'unknown.txt'
        extra.write_bytes(b'synthetic unknown')
        with self.assertRaises(ValueError):
            newer.uninstall()
        result = newer.uninstall(confirmed=True)
        self.assertEqual(extra.read_bytes(), b'synthetic unknown')
        self.assertFalse((newer.target / 'Tracker.lua').exists())
        self.assertTrue((Path(result['backup']) / 'Tracker.lua').is_file())

    def test_unknown_modified_and_payload_tampering_refused_without_writes(self):
        self.manager.target.mkdir()
        unknown = self.manager.target / 'Tracker.lua'
        unknown.write_bytes(b'unknown')
        with self.assertRaises(ValueError):
            self.manager.install(self.payload)
        self.assertEqual(unknown.read_bytes(), b'unknown')
        unknown.unlink()
        self.manager.target.rmdir()
        self.manager.install(self.payload)
        unknown.write_bytes(b'modified')
        with self.assertRaises(ValueError):
            self.manager.uninstall(confirmed=True)
        with self.assertRaises(ValueError):
            self.manager.install(self.payload)
        self.assertEqual(unknown.read_bytes(), b'modified')
        (self.payload / a.FILES[0]).write_bytes(b'tampered')
        with self.assertRaises(ValueError):
            self.manager.install(self.payload)

    def test_manifest_trust_and_path_allowlist(self):
        with self.assertRaises(ValueError):
            a.trusted_manifest(self.manifest, '0' * 64)
        value = json.loads(self.manifest)
        value['files']['../GuildOS/foreign.lua'] = '0' * 64
        raw = json.dumps(value).encode()
        with self.assertRaises(ValueError):
            a.trusted_manifest(raw, a.digest(raw))
        with self.assertRaises(ValueError):
            a.AddonManager(self.foreign.parent, self.manifest, a.digest(self.manifest))

    def test_symlink_target_and_payload_refused(self):
        self.manager.target.symlink_to(self.foreign.parent, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.manager.install(self.payload)
        self.manager.target.unlink()
        path = self.payload / 'Tracker.lua'
        path.unlink()
        path.symlink_to(self.foreign)
        with self.assertRaises(ValueError):
            self.manager.install(self.payload)

    def test_locked_update_restores_previous_bytes_and_keeps_backup(self):
        self.manager.install(self.payload)
        before = {n: (self.manager.target / n).read_bytes() for n in (*a.FILES, a.MARKER)}
        raw = self.release('2')
        newer = a.AddonManager(self.game, raw, a.digest(raw))
        write = a.atomic_write
        failed = False
        def locked(path, data):
            nonlocal failed
            if Path(path) == newer.target / 'Tracker.lua' and not failed:
                failed = True
                raise PermissionError('synthetic locked file')
            write(path, data)
        with patch.object(a, 'atomic_write', side_effect=locked):
            with self.assertRaisesRegex(OSError, 'rolled back'):
                newer.install(self.payload, known_manifests=((self.manifest, a.digest(self.manifest)),))
        self.assertEqual(before, {n: (newer.target / n).read_bytes() for n in before})

    def test_locked_uninstall_restores_files(self):
        self.manager.install(self.payload)
        original = Path.unlink
        def locked(path, *args, **kwargs):
            if path == self.manager.target / 'Tracker.lua':
                raise PermissionError('synthetic locked file')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'unlink', new=locked):
            with self.assertRaisesRegex(OSError, 'rolled back'):
                self.manager.uninstall(confirmed=True)
        self.assertTrue(self.manager.owned(((self.manifest, a.digest(self.manifest)),)))

    def test_external_change_during_failure_is_preserved_and_backup_retained(self):
        self.manager.install(self.payload)
        raw = self.release('2')
        newer = a.AddonManager(self.game, raw, a.digest(raw))
        write = a.atomic_write
        def concurrent_edit(path, data):
            if Path(path) == newer.target / 'Tracker.lua':
                (newer.target / a.FILES[0]).write_bytes(b'synthetic concurrent modification')
                raise PermissionError('synthetic locked second file')
            write(path, data)
        with patch.object(a, 'atomic_write', side_effect=concurrent_edit):
            with self.assertRaisesRegex(RuntimeError, 'Rollback incomplete'):
                newer.install(self.payload, known_manifests=((self.manifest, a.digest(self.manifest)),))
        self.assertEqual((newer.target / a.FILES[0]).read_bytes(), b'synthetic concurrent modification')
