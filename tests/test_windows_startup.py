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

    def test_build7_autostart_does_not_replace_build6_value(self):
        legacy_name = 'WoWForeverLevelTracker'
        legacy_command = 'C:\\Build6\\WoWForeverLevelTracker.exe'
        self.values[legacy_name] = (legacy_command, self.registry.REG_SZ)
        self.startup.enable()
        self.assertEqual(self.values[legacy_name], (legacy_command, self.registry.REG_SZ))
        self.assertEqual(list(self.values), [legacy_name, VALUE])

    def test_default_install_root_is_separate_from_build6(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(
                os.environ, {'LOCALAPPDATA': temp}):
            startup = Startup(registry=self.registry)
            self.assertEqual(
                startup.install_root,
                (Path(temp) / 'Programs' / 'WoWForeverLevelTracker' / 'Build7').resolve(),
            )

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
