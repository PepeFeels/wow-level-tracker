"""Synthetic opt-in cleanup checks; no real profile, credentials or game data."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'windows'))

import addon_manager
import profile_data
import uninstall_options
from bundled_addon import MANIFEST


class UninstallOptionsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.local = Path(self.temp.name)
        env = patch.dict(os.environ, {'LOCALAPPDATA': str(self.local)})
        env.start()
        self.addCleanup(env.stop)
        self.profile = profile_data.ensure_owned()
        self.game = self.local / 'SyntheticGame'
        (self.game / 'Data').mkdir(parents=True)
        (self.game / 'Wow.exe').write_bytes(b'MZsynthetic')
        self.addon = self.game / 'Interface' / 'AddOns' / 'GuildLevelTracker'
        self.addon.mkdir(parents=True)
        (self.addon / addon_manager.MARKER).write_bytes(MANIFEST)
        for name in addon_manager.FILES:
            (self.addon / name).write_bytes((ROOT / 'addon' / 'GuildLevelTracker' / name).read_bytes())
        self.saved = self.game / 'WTF' / 'Account' / 'Synthetic' / 'SavedVariables' / 'GuildLevelTracker.lua'
        self.saved.parent.mkdir(parents=True)
        self.saved.write_bytes(b'synthetic saved variables')
        self.foreign = self.game / 'Interface' / 'AddOns' / 'GuildOS' / 'keep.txt'
        self.foreign.parent.mkdir(parents=True)
        self.foreign.write_bytes(b'synthetic foreign data')
        (self.profile / 'gui_preferences.json').write_text(
            '{"wow_root":' + __import__('json').dumps(str(self.game)) + '}', encoding='utf-8')

    def assert_foreign_preserved(self):
        self.assertEqual(self.saved.read_bytes(), b'synthetic saved variables')
        self.assertEqual(self.foreign.read_bytes(), b'synthetic foreign data')

    def test_foreign_or_missing_profile_owner_stops_both_before_addon_removal(self):
        marker = self.profile / profile_data.MARKER
        for value in (b'foreign', None):
            with self.subTest(value=value):
                if value is None:
                    marker.unlink(missing_ok=True)
                else:
                    marker.write_bytes(value)
                with patch.object(uninstall_options, 'cleanup') as cleanup:
                    with self.assertRaises(ValueError):
                        uninstall_options.apply_cleanup(remove_data=True, remove_addon=True)
                    cleanup.assert_not_called()
                self.assertTrue((self.addon / 'Tracker.lua').is_file())
                self.assert_foreign_preserved()

    def test_modified_addon_stops_before_profile_cleanup(self):
        (self.addon / 'Tracker.lua').write_bytes(b'modified unknown addon')
        with patch.object(uninstall_options, 'cleanup') as cleanup:
            with self.assertRaises(ValueError):
                uninstall_options.apply_cleanup(remove_data=True, remove_addon=True)
            cleanup.assert_not_called()
        self.assertEqual((self.addon / 'Tracker.lua').read_bytes(), b'modified unknown addon')
        self.assertTrue((self.profile / 'gui_preferences.json').is_file())
        self.assert_foreign_preserved()

    def test_redirected_profile_file_stops_before_addon_removal(self):
        original = profile_data.ordinary_path
        def ordinary(path):
            return Path(path) != self.profile / 'gui_preferences.json' and original(path)
        with patch.object(profile_data, 'ordinary_path', side_effect=ordinary), \
             patch.object(uninstall_options, 'cleanup') as cleanup:
            with self.assertRaises(ValueError):
                uninstall_options.apply_cleanup(remove_data=True, remove_addon=True)
            cleanup.assert_not_called()
        self.assertTrue((self.addon / 'Tracker.lua').is_file())
        self.assert_foreign_preserved()

    def test_redirected_addon_target_stops_before_profile_cleanup(self):
        original = addon_manager.ordinary_path
        def ordinary(path):
            return Path(path) != self.addon and original(path)
        with patch.object(addon_manager, 'ordinary_path', side_effect=ordinary), \
             patch.object(uninstall_options, 'cleanup') as cleanup:
            with self.assertRaises(ValueError):
                uninstall_options.apply_cleanup(remove_data=True, remove_addon=True)
            cleanup.assert_not_called()
        self.assertTrue((self.addon / 'Tracker.lua').is_file())
        self.assertTrue((self.profile / 'gui_preferences.json').is_file())
        self.assert_foreign_preserved()

    def test_later_failure_reports_partial_cleanup_without_rollback_claim(self):
        with patch.object(uninstall_options, 'cleanup', side_effect=OSError('synthetic profile failure')) as cleanup:
            with self.assertRaisesRegex(OSError, 'synthetic profile failure'):
                uninstall_options.apply_cleanup(remove_data=True, remove_addon=True)
            cleanup.assert_called_once_with(confirmed=True)
        self.assertFalse((self.addon / 'Tracker.lua').exists())
        self.assertTrue((self.profile / 'gui_preferences.json').is_file())
        self.assert_foreign_preserved()

    def test_tk_dialog_still_calls_shared_cleanup_and_respects_failure(self):
        for failure, expected in ((None, 0), (ValueError('synthetic failure'), 1)):
            with self.subTest(failure=failure):
                commands = {}
                root = Mock()
                root.mainloop.side_effect = lambda: commands['Continue uninstall']()
                widget = Mock()
                def button(_parent, **kwargs):
                    commands[kwargs['text']] = kwargs['command']
                    return widget
                with patch.object(uninstall_options.tk, 'Tk', return_value=root), \
                     patch.object(uninstall_options.tk, 'BooleanVar', side_effect=[Mock(get=lambda: True), Mock(get=lambda: False)]), \
                     patch.object(uninstall_options.ttk, 'Frame', return_value=widget), \
                     patch.object(uninstall_options.ttk, 'Label', return_value=widget), \
                     patch.object(uninstall_options.ttk, 'Checkbutton', return_value=widget), \
                     patch.object(uninstall_options.ttk, 'Button', side_effect=button), \
                     patch.object(uninstall_options, 'apply_cleanup', side_effect=failure) as cleanup, \
                     patch.object(uninstall_options.messagebox, 'showerror') as error:
                    self.assertEqual(uninstall_options.main(), expected)
                    cleanup.assert_called_once_with(remove_data=True, remove_addon=False)
                    self.assertEqual(error.call_count, int(failure is not None))
                    if failure is not None:
                        self.assertIn('may already have completed', error.call_args.args[1])
