"""Critical native boundaries. Skips are never Windows acceptance evidence."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))


@unittest.skipUnless(sys.platform == 'win32', 'Native Windows desktop and credential set required')
class ImmersiveNativeTests(unittest.TestCase):
    def test_immersive_preview_states_pages_and_high_dpi(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
        import preview_windows_gui as preview
        kind = preview.immersive_preview_type()
        for dpi in (100, 125, 150, 200, 225):
            for size in ((1100, 720), (850, 560)):
                for state in preview.STATES:
                    with self.subTest(dpi=dpi, size=size, state=state), preview.offline_guard():
                        root = preview.gui.tk.Tk()
                        try:
                            root.tk.call('tk', 'scaling', 96 / 72 * dpi / 100)
                            window = kind(root, preview.load_data(), state)
                            root.geometry(f'{size[0]}x{size[1]}')
                            root.update()
                            self.assertEqual((root.winfo_width(), root.winfo_height()), size)
                            self.assertEqual(window.sidebar.winfo_children()[0].cget('text'), 'Overview')
                            for page in ('Overview', 'Settings', 'About'):
                                window.show_page(page)
                                root.update()
                                panel = {'Overview': window.overview, 'Settings': window.settings_page,
                                         'About': window.about_page}[page]
                                self.assertTrue(panel.winfo_ismapped())
                                self.assertLessEqual(panel.winfo_rootx() + panel.winfo_width(),
                                                     root.winfo_rootx() + root.winfo_width())
                                self.assertLessEqual(panel.winfo_rooty() + panel.winfo_height(),
                                                     root.winfo_rooty() + root.winfo_height())
                        finally:
                            root.destroy()

    def test_credential_manager_roundtrip_and_cleanup_exact_synthetic_target(self):
        from credential_manager import CredentialStore, NativeCredentials, target
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'oauth_session.dpapi'
            backend = NativeCredentials()
            store = CredentialStore(backend)
            self.addCleanup(backend.delete, target(path))
            store.save(path, {'token': 'SYNTHETIC_CREDENTIAL_MANAGER_TEST'})
            self.assertFalse(path.exists())
            self.assertEqual(CredentialStore(backend).load(path), {'token': 'SYNTHETIC_CREDENTIAL_MANAGER_TEST'})
            store.save(path, {})
            self.assertEqual(CredentialStore(backend).load(path), {})

    def test_navigation_and_tray_close_open_exit_in_synthetic_profile(self):
        import tkinter as tk
        from immersive_client import ImmersiveWindow, NAVIGATION, SETTINGS
        from native_tray import TrayIcon
        root = tk.Tk()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as folder, \
                patch.dict(os.environ, {'LOCALAPPDATA': folder}), \
                patch('socket.socket', side_effect=AssertionError('Native layout must be offline')), \
                patch.object(ImmersiveWindow, 'receiver_settings') as settings, \
                patch.object(ImmersiveWindow, 'update_visibility'), \
                patch('immersive_client.Startup') as startup, \
                patch('gui_client.Startup') as legacy_startup:
            legacy_startup.return_value.enabled.return_value = False
            startup.return_value.enabled.return_value = False
            settings.return_value.current.return_value = 'https://synthetic.invalid'
            settings.return_value.select.return_value = Mock(base='https://synthetic.invalid')
            window = ImmersiveWindow(root)
            self.addCleanup(window._cancel_after)
            self.assertIsInstance(window.tray, TrayIcon)  # No silent tray waiver on Windows.
            self.addCleanup(window.tray.close)
            self.assertEqual(NAVIGATION, ('Overview', 'Settings', 'About'))
            self.assertEqual(SETTINGS, ('General', 'Synchronization', 'Appearance', 'Diagnostics'))
            self.assertTrue(window.auto_sync.get())
            self.assertEqual(root.minsize(), (850, 560))
            root.update()
            window.close()
            root.update()
            self.assertEqual(root.state(), 'withdrawn')
            window.open_window()
            root.update()
            self.assertEqual(root.state(), 'normal')
            window.show_diagnostics()
            root.update()
            self.assertTrue(window.settings_page.winfo_ismapped())
