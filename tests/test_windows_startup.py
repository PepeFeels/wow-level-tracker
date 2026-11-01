"""Synthetic registry tests; native mutex lifecycle must run on Windows."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
from windows_startup import Startup, SingleInstance, VALUE
from product_version import INSTALLATION_ID, QT_INSTALL_DIRECTORY, QT_STARTUP_VALUE


class StartupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.exe = self.folder / 'WoWForeverLevelTracker.exe'
        self.exe.write_bytes(b'MZsynthetic')
        self.exe.with_name('SHA256SUMS.txt').write_text(hashlib.sha256(self.exe.read_bytes()).hexdigest() + '  ' + self.exe.name + '\n')
        self.registry = MagicMock()
        self.values = {}
        self.registry.SetValueEx.side_effect = lambda key, name, reserved, kind, value: self.values.__setitem__(name, (value, kind))
        def read(key, name):
            if name not in self.values:
                raise FileNotFoundError()
            return self.values[name]
        def delete(key, name):
            if name not in self.values:
                raise FileNotFoundError()
            del self.values[name]
        self.registry.QueryValueEx.side_effect = read
        self.registry.DeleteValue.side_effect = delete
        self.startup = Startup(self.exe, registry=self.registry, install_root=self.folder)

    def test_enable_repeat_disable_repeat(self):
        self.assertFalse(self.startup.enabled())
        self.startup.enable()
        self.startup.enable()
        self.assertTrue(self.startup.enabled())
        self.assertEqual(list(self.values), [VALUE])
        self.assertEqual(self.values[VALUE][0], self.startup.command())
        self.startup.disable()
        self.startup.disable()
        self.assertFalse(self.startup.enabled())

    def test_product_autostart_does_not_replace_build7_value(self):
        legacy = 'WoWForeverLevelTrackerBuild7'
        self.values[legacy] = ('C:\\SyntheticBuild7\\tracker.exe', self.registry.REG_SZ)
        self.startup.enable()
        self.assertEqual(self.values[legacy][0], 'C:\\SyntheticBuild7\\tracker.exe')
        self.assertEqual(set(self.values), {legacy, VALUE})

    def test_foreign_generic_startup_entry_cannot_be_replaced(self):
        before = ('C:\\SyntheticBuild6\\tracker.exe', self.registry.REG_SZ)
        self.values[VALUE] = before
        with self.assertRaisesRegex(ValueError, 'preserved'):
            self.startup.enable()
        self.assertEqual(self.values[VALUE], before)
        self.registry.SetValueEx.assert_not_called()

    def test_default_product_install_root_is_separate_from_build7(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'LOCALAPPDATA': folder}):
            startup = Startup(registry=self.registry)
            self.assertEqual(startup.install_root, (Path(folder) / 'Programs' / 'WoWForeverLevelTracker').resolve())
            self.assertNotEqual(startup.install_root, (Path(folder) / 'Programs' / 'WoWForeverLevelTracker' / 'Build7').resolve())
    def test_missing_or_unverified_exe_never_writes(self):
        self.exe.unlink()
        with self.assertRaises(ValueError):
            self.startup.enable()
        self.registry.SetValueEx.assert_not_called()
        self.exe.write_bytes(b'tampered')
        with self.assertRaises(ValueError):
            self.startup.enable()
        self.registry.SetValueEx.assert_not_called()

    def test_temporary_build_path_rejected(self):
        self.startup.install_root = self.folder / 'installed'
        with self.assertRaises(ValueError):
            self.startup.enable()
        self.registry.SetValueEx.assert_not_called()

    def test_disable_preserves_entry_redirected_to_another_installation(self):
        self.values[VALUE] = ('"C:\\SyntheticFallback\\tracker.exe"', self.registry.REG_SZ)
        self.startup.disable()
        self.assertIn(VALUE, self.values)
        self.registry.DeleteValue.assert_not_called()

    def test_background_startup_exact_command_and_argument_allowlist(self):
        hidden = Startup(self.exe, registry=self.registry, install_root=self.folder, arguments=('--background',))
        hidden.enable()
        self.assertTrue(hidden.enabled())
        self.assertTrue(self.values[VALUE][0].endswith(' --background'))
        hidden.disable()
        self.assertNotIn(VALUE, self.values)
        with self.assertRaises(ValueError):
            Startup(self.exe, arguments=('--arbitrary',))

    def _qt_startup(self, local_data):
        qt_folder = self.folder / QT_INSTALL_DIRECTORY
        qt_folder.mkdir()
        qt_exe = qt_folder / 'PepeLevelTrackerQt.exe'
        qt_exe.write_bytes(b'MZsynthetic-qt')
        qt_exe.with_name('SHA256SUMS.txt').write_text(
            hashlib.sha256(qt_exe.read_bytes()).hexdigest() + '  ' + qt_exe.name + '\n')
        return Startup(qt_exe, registry=self.registry, install_root=qt_folder,
                       arguments=('--background',), value_name=QT_STARTUP_VALUE, qt_mode=True)

    def _owned_legacy_tk(self, local_data):
        legacy = local_data / 'Programs' / 'WoWForeverLevelTracker'
        legacy.mkdir(parents=True)
        exe = legacy / 'WoWForeverLevelTracker.exe'
        exe.write_bytes(b'MZsynthetic-owned-tk')
        (legacy / 'installation-owner.txt').write_text(INSTALLATION_ID, encoding='ascii')
        (legacy / 'SHA256SUMS.txt').write_text(
            hashlib.sha256(exe.read_bytes()).hexdigest() + '  ' + exe.name + '\n', encoding='ascii')
        return exe

    def test_qt_autostart_migrates_only_verified_owned_tk_entry(self):
        local_data = self.folder / 'local'
        legacy_exe = self._owned_legacy_tk(local_data)
        legacy_command = '"' + str(legacy_exe) + '" --background'
        self.values[VALUE] = (legacy_command, self.registry.REG_SZ)
        qt = self._qt_startup(local_data)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(local_data)}):
            qt.enable()
        self.assertEqual(set(self.values), {VALUE})
        self.assertEqual(self.values[VALUE][0], qt.command())
        qt.disable()
        self.assertNotIn(VALUE, self.values)

    def test_explicit_qt_autostart_enable_is_applied_for_owned_tk_profile(self):
        local_data = self.folder / 'local'
        self._owned_legacy_tk(local_data)
        qt = self._qt_startup(local_data)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(local_data)}):
            qt.enable()
        self.assertEqual(self.values[VALUE][0], qt.command())

    def test_qt_autostart_uses_fresh_install_default_without_legacy_profile(self):
        local_data = self.folder / 'local'
        qt = self._qt_startup(local_data)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(local_data)}):
            qt.enable()
        self.assertEqual(set(self.values), {VALUE})
        self.assertEqual(self.values[VALUE][0], qt.command())

    def test_qt_autostart_preserves_foreign_shared_run_entry(self):
        local_data = self.folder / 'local'
        foreign = ('C:\\SyntheticForeign\\tracker.exe --background', self.registry.REG_SZ)
        self.values[VALUE] = foreign
        qt = self._qt_startup(local_data)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(local_data)}):
            with self.assertRaisesRegex(ValueError, 'preserved'):
                qt.enable()
        self.assertEqual(self.values[VALUE], foreign)
        self.registry.SetValueEx.assert_not_called()

    def test_qt_autostart_refuses_to_coexist_with_build7_run_value(self):
        legacy = 'WoWForeverLevelTrackerBuild7'
        prior = ('C:\\SyntheticBuild7\\WoWForeverLevelTracker.exe --background',
                 self.registry.REG_SZ)
        self.values[legacy] = prior
        qt = self._qt_startup(self.folder / 'local')
        with self.assertRaisesRegex(ValueError, 'Build 7 startup entry exists'):
            qt.enable()
        self.assertEqual(self.values, {legacy: prior})
        self.registry.SetValueEx.assert_not_called()

    def test_qt_autostart_refuses_tk_command_without_owned_marker(self):
        local_data = self.folder / 'local'
        legacy = local_data / 'Programs' / 'WoWForeverLevelTracker'
        legacy.mkdir(parents=True)
        legacy_exe = legacy / 'WoWForeverLevelTracker.exe'
        legacy_exe.write_bytes(b'MZ-unverified-tk')
        old_command = ('"' + str(legacy_exe) + '" --background', self.registry.REG_SZ)
        self.values[VALUE] = old_command
        qt = self._qt_startup(local_data)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(local_data)}):
            with self.assertRaisesRegex(ValueError, 'preserved'):
                qt.enable()
        self.assertEqual(self.values[VALUE], old_command)
        self.registry.SetValueEx.assert_not_called()

    def test_qt_autostart_refuses_modified_tk_exe(self):
        local_data = self.folder / 'local'
        legacy_exe = self._owned_legacy_tk(local_data)
        legacy_command = ('"' + str(legacy_exe) + '" --background', self.registry.REG_SZ)
        legacy_exe.write_bytes(b'MZ-modified-after-install')
        self.values[VALUE] = legacy_command
        qt = self._qt_startup(local_data)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(local_data)}):
            with self.assertRaisesRegex(ValueError, 'preserved'):
                qt.enable()
        self.assertEqual(self.values[VALUE], legacy_command)
        self.registry.SetValueEx.assert_not_called()

    def test_tk_and_qt_have_one_shared_owned_startup_slot(self):
        local_data = self.folder / 'local'
        self._owned_legacy_tk(local_data)
        qt = self._qt_startup(local_data)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(local_data)}):
            qt.enable()
        qt.disable()
        self.assertNotIn(QT_STARTUP_VALUE, self.values)

    def test_qt_disable_does_not_remove_a_restored_tk_command(self):
        local_data = self.folder / 'local'
        legacy_exe = self._owned_legacy_tk(local_data)
        legacy_command = ('"' + str(legacy_exe) + '" --background', self.registry.REG_SZ)
        self.values[VALUE] = legacy_command
        qt = self._qt_startup(local_data)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(local_data)}):
            qt.disable()
        self.assertEqual(self.values[VALUE], legacy_command)
        self.registry.DeleteValue.assert_not_called()

    def test_qt_startup_refuses_foreign_shared_value_without_modification(self):
        foreign = ('C:\\SyntheticForeign\\tracker.exe --background', self.registry.REG_SZ)
        self.values[QT_STARTUP_VALUE] = foreign
        qt = self._qt_startup(self.folder / 'local')
        with self.assertRaisesRegex(ValueError, 'preserved'):
            qt.enable()
        self.assertEqual(self.values[QT_STARTUP_VALUE], foreign)
        self.registry.SetValueEx.assert_not_called()

    def test_moved_installation_replaces_stale_entry(self):
        self.startup.enable()
        new = self.folder / 'new.exe'
        self.exe.rename(new)
        self.assertFalse(self.startup.enabled())
        new.with_name('SHA256SUMS.txt').write_text(hashlib.sha256(new.read_bytes()).hexdigest() + '  ' + new.name)
        replacement = Startup(new, registry=self.registry, install_root=self.folder)
        self.assertFalse(replacement.enabled())
        replacement.enable()
        self.assertTrue(replacement.enabled())
        self.assertEqual(len(self.values), 1)

    @unittest.skipUnless(os.name == 'nt', 'Native Windows mutex required')
    def test_native_single_instance_release(self):
        first, second, third = SingleInstance(), SingleInstance(), SingleInstance()
        self.addCleanup(first.close)
        self.addCleanup(second.close)
        self.addCleanup(third.close)
        self.assertTrue(first.acquire())
        self.assertFalse(second.acquire())
        first.close()
        self.assertTrue(third.acquire())

    @unittest.skipUnless(os.name == 'nt', 'Native Windows mutex required')
    def test_native_single_instance_across_processes(self):
        import subprocess
        guard = SingleInstance()
        self.addCleanup(guard.close)
        self.assertTrue(guard.acquire())
        code = "from windows_startup import SingleInstance; s=SingleInstance(); print(s.acquire()); s.close()"
        result = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).resolve().parents[1] / 'windows', capture_output=True, text=True, timeout=10, check=True)
        self.assertEqual(result.stdout.strip(), 'False')
        guard.close()
        result = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).resolve().parents[1] / 'windows', capture_output=True, text=True, timeout=10, check=True)
        self.assertEqual(result.stdout.strip(), 'True')
