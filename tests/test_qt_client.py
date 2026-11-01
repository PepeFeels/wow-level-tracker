"""Offline Qt binding checks. No product profile, game folder or network access."""
import sys
import os
import subprocess
import tempfile
import unittest
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'windows'))


class FakePreferences:
    def __init__(self):
        self.saved_path = ''

    def wow_root(self):
        return ''

    def saved_file(self):
        return self.saved_path


class FakeJournal:
    def last_success(self):
        return 'Never'


class FakeBackend:
    def __init__(self):
        self.preferences = FakePreferences()
        self.receiver = 'https://example.invalid'
        self.user = None
        self.calls = []
        self.enrolled_keys = set()
        self.auto = False
        self.startup = False
        self.installation_path = None
        self.observer = type('Observer', (), {'observe': lambda self, text: True})()

    def session_user(self):
        return self.user

    def automatic(self):
        return self.auto

    def autostart(self):
        return self.startup

    def installation(self):
        return self.installation_path

    def journal(self):
        return FakeJournal()

    def records(self):
        return [{'name': 'Testhero', 'realm': 'Testrealm', 'class': 'MAGE', 'level': 12}]

    def enrolled(self):
        return self.enrolled_keys

    def login(self):
        self.calls.append('login')
        self.user = '123456789'
        return self.user

    def logout(self):
        self.calls.append('logout')
        self.user = None

    def choose_installation(self, path):
        self.calls.append(('installation', path))
        self.installation_path = type('Installation', (), {'root': Path(path)})()

    def choose_savedvariables(self, path):
        self.calls.append(('savedvariables', path))

    def discover_installations(self):
        self.calls.append('discover')
        return []

    def addon_manager(self):
        return type('Manager', (), {
            'target': Path('C:/SyntheticWoW/Interface/AddOns/GuildLevelTracker'),
            'check_path': lambda self: None,
            'owned': lambda self, _known: False})()

    def install_addon(self):
        self.calls.append('install_addon')

    def remove_addon(self):
        self.calls.append('remove_addon')

    def file_text(self):
        return 'synthetic-snapshot'

    def sync(self, *, automatic=False):
        self.calls.append(('sync', automatic))
        return {'sent': 1, 'skipped': 0, 'failed': 0}

    def enroll(self, name, realm):
        self.calls.append(('enroll', name, realm))
        self.enrolled_keys.add(name + '|' + realm)

    def unregister(self, name, realm):
        self.calls.append(('unregister', name, realm))
        self.enrolled_keys.discard(name + '|' + realm)

    def set_automatic(self, enabled):
        self.calls.append(('automatic', enabled))
        self.auto = enabled

    def set_autostart(self, enabled):
        self.calls.append(('autostart', enabled))
        self.startup = enabled

    def set_receiver(self, value):
        self.calls.append(('receiver', value))
        self.receiver = value


class QtClientTests(unittest.TestCase):
    @staticmethod
    def make_window(backend, *, tray=False):
        from PySide6.QtWidgets import QApplication
        from qt_client import ClientWindow
        app = QApplication.instance() or QApplication([])
        app.setStyle('Fusion')
        app.setStyleSheet((ROOT / 'windows' / 'qt_prototype.qss').read_text(encoding='utf-8'))
        if tray:
            window = ClientWindow(backend)
        else:
            with patch('qt_client.QSystemTrayIcon.isSystemTrayAvailable', return_value=False):
                window = ClientWindow(backend)
        window.show()
        app.processEvents()
        return window

    @staticmethod
    def complete(window):
        window.pending[0].result(timeout=2)
        window.poll_work()

    def test_live_binding_with_fake_backend(self):
        from PySide6.QtWidgets import QPushButton, QTableWidget, QLineEdit
        window = self.make_window(FakeBackend())
        try:
            self.assertEqual(window.findChild(QTableWidget).item(0, 0).text(), 'Testhero')
            self.assertEqual(window.findChild(QLineEdit, 'installationPath').text(), '')
            self.assertTrue(window.findChild(QPushButton, 'installationBrowse').isEnabled())
            self.assertTrue(window.findChild(QPushButton, 'discordLogin').isEnabled())
        finally:
            window.close()

    def test_application_window_and_tray_use_the_existing_product_logo(self):
        from PySide6.QtWidgets import QApplication
        from qt_client import ClientWindow
        from qt_prototype import PRODUCT_ICON, product_icon
        app = QApplication.instance() or QApplication([])
        app.setWindowIcon(product_icon())
        with patch('qt_client.QSystemTrayIcon.isSystemTrayAvailable', return_value=True):
            window = ClientWindow(FakeBackend())
        try:
            self.assertFalse(app.windowIcon().isNull())
            self.assertFalse(window.windowIcon().isNull())
            self.assertFalse(window.tray.icon().isNull())
            self.assertEqual(PRODUCT_ICON.name, 'WoW_Forever_Logo.png')
            self.assertEqual(window.windowIcon().pixmap(32, 32).toImage(),
                             product_icon().pixmap(32, 32).toImage())
            self.assertEqual(window.tray.icon().pixmap(32, 32).toImage(),
                             product_icon().pixmap(32, 32).toImage())
        finally:
            window.close()

    def test_development_footer_is_two_lines_and_status_labels_fit(self):
        from PySide6.QtWidgets import QLabel
        from qt_prototype import MainWindow
        from product_version import DEVELOPMENT_VERSION
        window = MainWindow()
        try:
            footer = next(widget for widget in window.findChildren(QLabel)
                          if widget.text().startswith('Version: '))
            self.assertEqual(footer.text(), f'Version: {DEVELOPMENT_VERSION}\nProperty of: Not you')
            self.assertGreaterEqual(footer.minimumHeight(), footer.fontMetrics().lineSpacing() * 2)
        finally:
            window.close()

    def test_two_page_navigation_contains_responsive_three_column_settings(self):
        from PySide6.QtWidgets import QApplication, QCheckBox, QPushButton
        window = self.make_window(FakeBackend())
        try:
            navigation = [button.text() for button in window.findChildren(QPushButton, 'navButton')]
            self.assertEqual(navigation, ['Overview', 'Settings'])
            self.assertEqual(window.pages.count(), 2)
            self.assertEqual(set(window.settings_cards), {'Settings', 'Setup', 'About'})
            self.assertIsNotNone(window.pages.widget(0).findChild(QCheckBox, 'automaticSync'))
            self.assertEqual(set(window.setup_controls), {
                'sign_in', 'choose_installation', 'register', 'discover',
                'install_addon', 'remove_addon'})
            self.assertIsNotNone(window.choose_savedvariables)
            self.assertIsNotNone(window.logout_button)
            self.assertIsNotNone(window.settings_receiver_button)

            window.show()
            window.resize(1200, 800)
            app = QApplication.instance()
            app.processEvents()
            window.select_page(1)
            app.processEvents()
            self.assertEqual([window.settings_grid.getItemPosition(i)[:2]
                              for i in range(3)], [(0, 0), (0, 1), (0, 2)])
            window.resize(1536, 1000)
            app.processEvents()
            self.assertEqual([window.settings_grid.getItemPosition(i)[1]
                              for i in range(3)], [0, 1, 2])
            self.assertTrue(max(window.settings_grid.itemAt(i).widget().width()
                                for i in range(3)) > 0)

            # At this window width the viewport is below the old fixed 900px
            # breakpoint, while still wide enough for three usable cards.
            window.resize(1200, 800)
            app.processEvents()
            self.assertEqual([window.settings_grid.getItemPosition(i)[:2]
                              for i in range(3)], [(0, 0), (0, 1), (0, 2)])
            widths = [window.settings_cards[name][0].width()
                      for name in ('Settings', 'Setup', 'About')]
            self.assertLessEqual(max(widths) - min(widths), 2, widths)
            self.assertGreaterEqual(min(widths), window._settings_minimum_card_width)

            window.resize(1100, 800)
            app.processEvents()
            self.assertEqual([window.settings_grid.getItemPosition(i)[:2]
                              for i in range(3)], [(0, 0), (0, 1), (1, 0)])

            window.resize(850, 800)
            app.processEvents()
            self.assertEqual([window.settings_grid.getItemPosition(i)[:2]
                              for i in range(3)], [(0, 0), (1, 0), (2, 0)])
        finally:
            window.close()

    def test_setup_statuses_reflect_verified_state_and_fail_closed(self):
        from pathlib import Path
        from types import SimpleNamespace
        backend = FakeBackend()
        backend.user = 'synthetic-user'
        backend.installation_path = SimpleNamespace(root=Path('C:/SyntheticWoW'))
        backend.preferences.saved_path = 'C:/SyntheticWoW/GuildLevelTracker.lua'
        backend.enrolled_keys.add('Testhero|Testrealm')
        class Manager:
            target = SimpleNamespace(exists=lambda: True)
            def check_path(self):
                return None
            def owned(self, _known):
                return True
        backend.addon_manager = lambda: Manager()
        window = self.make_window(backend)
        try:
            window.refresh()
            window.table.selectRow(0)
            window._refresh_setup_statuses()
            status = {name: widget.text() for name, widget in window.setup_status.items()}
            self.assertEqual(status['discord'], 'Signed in')
            self.assertEqual(status['installation'], 'Installation selected and verified')
            self.assertEqual(status['savedvariables'], 'Selected and readable')
            self.assertEqual(status['registration'], 'Registered')
            self.assertEqual(status['addon_install'], 'Installed (verified)')
            self.assertEqual(status['addon_remove'], 'Installed (verified)')
            self.assertEqual(window.saved_path_label.text(), backend.preferences.saved_path)

            backend.addon_manager = lambda: type('UnknownManager', (), {
                'target': SimpleNamespace(exists=lambda: True),
                'check_path': lambda self: None,
                'owned': lambda self, _known: False})()
            window._refresh_setup_statuses()
            self.assertEqual(window.setup_status['addon_install'].text(),
                             'Unknown or modified; preserved')
            self.assertEqual(window.setup_status['addon_install'].property('statusKind'), 'warning')
        finally:
            window.close()

    def test_development_version_matches_qt_title_and_version_command(self):
        import io
        import qt_client
        from product_version import DEVELOPMENT_VERSION, VERSION
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            self.assertEqual(window.windowTitle(), f"Pepe's Level Tracker {DEVELOPMENT_VERSION}")
        finally:
            window.close()
        output = io.StringIO()
        with patch.object(sys, 'argv', ['qt_client.py', '--version']), patch('sys.stdout', output):
            self.assertEqual(qt_client.main(), 0)
        self.assertEqual(output.getvalue().strip(), DEVELOPMENT_VERSION)
        self.assertEqual(VERSION, '0.2.0')

    def test_windows_app_user_model_id_setter_is_platform_gated(self):
        import qt_client
        with patch.object(qt_client.os, 'name', 'posix'):
            self.assertIsNone(qt_client.set_windows_app_user_model_id())

    def test_discord_login_account_page_and_logout_are_delegated(self):
        from PySide6.QtWidgets import QPushButton
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            window.login_button.click()
            self.assertEqual(window.feedback.text(), 'Discord sign-in…')
            self.complete(window)
            self.assertIn('login', backend.calls)
            self.assertEqual(window.feedback.text(), 'Ready')
            self.assertIn('123456789', window.findChild(__import__('PySide6.QtWidgets', fromlist=['QLabel']).QLabel, 'characterName').text())
            window.login_button.click()
            self.assertEqual(window.pages.currentIndex(), 1)
            logout = next(b for b in window.findChildren(QPushButton) if b.text() == 'Log out')
            logout.click()
            self.assertEqual(window.feedback.text(), 'Logging out…')
            self.complete(window)
            self.assertIn('logout', backend.calls)
            self.assertIsNone(backend.user)
            self.assertEqual(window.feedback.text(), 'Ready')
        finally:
            window.close()

    def test_installation_file_preferences_and_receiver_are_delegated(self):
        from PySide6.QtWidgets import QFileDialog, QInputDialog
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            with patch.object(QFileDialog, 'getExistingDirectory', return_value='C:/SyntheticWoW'):
                window.browse.click()
            self.assertIn(('installation', 'C:/SyntheticWoW'), backend.calls)
            self.assertEqual(window.install_status.text.text(), 'Installation found')
            with patch.object(QFileDialog, 'getOpenFileName', return_value=('C:/Synthetic/GuildLevelTracker.lua', '')):
                window.choose_file()
            self.assertIn(('savedvariables', 'C:/Synthetic/GuildLevelTracker.lua'), backend.calls)
            window.auto.setChecked(True)
            window.startup.setChecked(True)
            self.assertIn(('automatic', True), backend.calls)
            self.assertIn(('autostart', True), backend.calls)
            with patch.object(QInputDialog, 'getText', return_value=('https://staging.invalid', True)):
                window.receiver_button.click()
            self.assertIn(('receiver', 'https://staging.invalid'), backend.calls)
            self.assertEqual(window.pages.count(), 2)
        finally:
            window.close()

    def test_registration_and_manual_automatic_sync_are_delegated(self):
        from PySide6.QtWidgets import QMessageBox
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            window.table.selectRow(0)
            with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
                window.enroll_selected()
            self.complete(window)
            self.assertIn(('enroll', 'Testhero', 'Testrealm'), backend.calls)
            window.sync_button.click()
            self.complete(window)
            self.assertIn(('sync', False), backend.calls)
            self.assertEqual(window.feedback.text(), 'Sync: 1 sent, 0 skipped, 0 failed')
            window.auto.setChecked(True)
            window.watch_file()
            self.complete(window)
            self.assertIn(('sync', True), backend.calls)
            window.table.selectRow(0)
            with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
                window.unregister_selected()
            self.complete(window)
            self.assertIn(('unregister', 'Testhero', 'Testrealm'), backend.calls)
        finally:
            window.close()

    def test_automatic_sync_does_not_send_until_file_is_stable_and_character_is_enrolled(self):
        from browser_client import WorkflowError
        backend = FakeBackend()
        backend.file_text = Mock(return_value='synthetic-savedvariables')
        backend.observer = Mock()
        backend.observer.observe.return_value = False
        window = self.make_window(backend)
        try:
            window.auto.setChecked(True)
            backend.file_text.side_effect = WorkflowError('No SavedVariables file selected')
            window.watch_file()
            self.assertFalse(any(call[0] == 'sync' for call in backend.calls
                                 if isinstance(call, tuple)))

            backend.file_text.side_effect = None
            window.watch_file()
            backend.observer.observe.assert_called_with('synthetic-savedvariables')
            self.assertFalse(any(call[0] == 'sync' for call in backend.calls
                                 if isinstance(call, tuple)))

            backend.enrolled_keys.add('Testhero|Testrealm')
            backend.observer.observe.return_value = True
            window.watch_file()
            self.complete(window)
            self.assertIn(('sync', True), backend.calls)
        finally:
            window.close()

    def test_preference_write_failure_restores_actual_checkbox_state(self):
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            backend.set_automatic = Mock(side_effect=OSError('synthetic write failure'))
            window.auto.setChecked(True)
            self.assertFalse(window.auto.isChecked())
            self.assertIn('could not be saved', window.feedback.text())
        finally:
            window.close()

        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            backend.set_autostart = Mock(side_effect=OSError('synthetic registry failure'))
            window.startup.setChecked(True)
            self.assertFalse(window.startup.isChecked())
            self.assertIn('could not be verified', window.feedback.text())
        finally:
            window.close()

    def test_five_character_limit_and_worker_failure(self):
        from browser_client import WorkflowError
        backend = FakeBackend()
        backend.enrolled_keys = {'A|R', 'B|R', 'C|R', 'D|R', 'E|R'}
        window = self.make_window(backend)
        try:
            window.table.selectRow(0)
            window.enroll_selected()
            self.assertNotIn(('enroll', 'Testhero', 'Testrealm'), backend.calls)
            def outage(*, automatic=False):
                raise WorkflowError('Synthetic receiver outage')
            backend.sync = outage
            window.sync_button.click()
            with self.assertRaises(WorkflowError):
                window.pending[0].result(timeout=2)
            window.poll_work()
            self.assertTrue(window.sync_button.isEnabled())
            self.assertIn('Synthetic receiver outage', window.feedback.text())
        finally:
            window.close()

    def test_request_error_is_displayed_but_unknown_exception_is_sanitized(self):
        from browser_client import RequestError

        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            def denied(*, automatic=False):
                raise RequestError('Discord membership could not be checked; try again later.', 403)

            backend.sync = denied
            window.sync_button.click()

            with self.assertRaises(RequestError):
                window.pending[0].result(timeout=2)

            window.poll_work()

            self.assertIn('Discord membership could not be checked', window.feedback.text())
            self.assertTrue(window.sync_button.isEnabled())
        finally:
            window.close()

        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            secret = 'SYNTHETIC_INTERNAL_SECRET'

            def internal_failure(*, automatic=False):
                raise RuntimeError(secret)

            backend.sync = internal_failure
            window.sync_button.click()

            with self.assertRaises(RuntimeError):
                window.pending[0].result(timeout=2)

            window.poll_work()

            self.assertNotIn(secret, window.feedback.text())
            self.assertEqual(
                window.feedback.text(),
                'Operation failed; check local setup.'
            )
            self.assertTrue(window.sync_button.isEnabled())
        finally:
            window.close()
    def test_tray_pause_and_resume_use_preference_binding(self):
        from PySide6.QtWidgets import QSystemTrayIcon
        backend = FakeBackend()
        with patch.object(QSystemTrayIcon, 'isSystemTrayAvailable', return_value=True), \
             patch.object(QSystemTrayIcon, 'show'):
            window = self.make_window(backend, tray=True)
        try:
            actions = {action.text(): action for action in window.tray.contextMenu().actions()}
            actions['Resume auto sync'].trigger()
            actions['Pause auto sync'].trigger()
            self.assertIn(('automatic', True), backend.calls)
            self.assertIn(('automatic', False), backend.calls)
        finally:
            window.tray.hide()
            window.close()

    def test_profile_selection_is_blocked_while_backend_is_busy(self):
        from PySide6.QtWidgets import QFileDialog, QInputDialog
        window = self.make_window(FakeBackend())
        try:
            window.pending = (Future(), None, 'Busy…')
            with patch.object(QInputDialog, 'getText') as receiver_dialog, \
                 patch.object(QFileDialog, 'getOpenFileName') as file_dialog:
                window.edit_receiver()
                window.choose_file()
            receiver_dialog.assert_not_called()
            file_dialog.assert_not_called()
        finally:
            window.pending = None
            window.close()

    def test_discord_labels_and_development_footer_fit_at_windows_scale_factors(self):
        child = r'''import sys
from pathlib import Path
root = Path.cwd()
sys.path.insert(0, str(root / "windows"))
sys.path.insert(0, str(root / "tests"))
from PySide6.QtWidgets import QApplication, QLabel, QPushButton
from product_version import DEVELOPMENT_VERSION
from test_qt_client import FakeBackend, QtClientTests
app = QApplication.instance() or QApplication([])
window = QtClientTests.make_window(FakeBackend())
app.processEvents()
for name in ("status", "characterName"):
    widget = window.findChild(QLabel, name)
    required = widget.fontMetrics().height() + widget.contentsMargins().top() + widget.contentsMargins().bottom()
    assert widget.height() >= required, (name, widget.height(), required)
version = next(label for label in window.findChildren(QLabel) if label.objectName() == "muted" and label.text().startswith("Version:"))
assert version.text() == f"Version: {DEVELOPMENT_VERSION}\nProperty of: Not you"
assert version.height() >= version.fontMetrics().lineSpacing() * 2 + version.contentsMargins().top() + version.contentsMargins().bottom()
def assert_settings_controls_fit():
    for button in window.pages.widget(1).findChildren(QPushButton):
        if button.isVisible():
            required = button.fontMetrics().horizontalAdvance(button.text())
            assert required <= button.contentsRect().width(), (button.text(), required, button.width())
window.select_page(1)
window.resize(1536, 1000)
app.processEvents()
assert [window.settings_grid.getItemPosition(i)[1] for i in range(3)] == [0, 1, 2]
widths = [window.settings_cards[name][0].width() for name in ("Settings", "Setup", "About")]
assert max(widths) - min(widths) <= 2, widths
assert_settings_controls_fit()
window.resize(1200, 800)
app.processEvents()
assert [window.settings_grid.getItemPosition(i)[:2] for i in range(3)] == [(0, 0), (0, 1), (0, 2)]
widths = [window.settings_cards[name][0].width() for name in ("Settings", "Setup", "About")]
assert max(widths) - min(widths) <= 2, widths
assert min(widths) >= window._settings_minimum_card_width, widths
assert_settings_controls_fit()
window.resize(1100, 800)
app.processEvents()
assert [window.settings_grid.getItemPosition(i)[:2] for i in range(3)] == [(0, 0), (0, 1), (1, 0)]
assert_settings_controls_fit()
window.resize(850, 800)
app.processEvents()
assert [window.settings_grid.getItemPosition(i)[:2] for i in range(3)] == [(0, 0), (1, 0), (2, 0)]
assert_settings_controls_fit()
window.close()
'''
        for scale in ('1.0', '1.25', '1.5'):
            with self.subTest(scale=scale):
                environment = {
                    **os.environ,
                    'QT_QPA_PLATFORM': 'offscreen',
                    'QT_SCALE_FACTOR': scale,
                }
                result = subprocess.run(
                    [sys.executable, '-B', '-c', child], cwd=ROOT,
                    env=environment, capture_output=True, text=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_setup_step_uses_existing_login_operation(self):
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            window.select_page(1)
            login = window.setup_controls['sign_in']
            self.assertEqual(login.text(), 'Sign in')
            login.click()
            self.complete(window)
            self.assertEqual(backend.user, '123456789')
        finally:
            window.close()

    def test_settings_and_setup_controls_keep_existing_actions_reachable(self):
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            window.select_page(1)
            with patch.object(QFileDialog, 'getExistingDirectory', return_value='C:/SyntheticWoW'):
                window.setup_controls['choose_installation'].click()
            self.assertIn(('installation', 'C:/SyntheticWoW'), backend.calls)

            with patch.object(QFileDialog, 'getOpenFileName',
                              return_value=('C:/Synthetic/GuildLevelTracker.lua', '')):
                window.choose_savedvariables.click()
            self.assertIn(('savedvariables', 'C:/Synthetic/GuildLevelTracker.lua'), backend.calls)

            window.setup_controls['discover'].click()
            self.assertIn('discover', backend.calls)
            self.assertEqual(window.setup_status['discovery'].text(),
                             'No verified installations found')

            window.table.selectRow(0)
            with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
                window.setup_controls['register'].click()
            self.complete(window)
            self.assertIn(('enroll', 'Testhero', 'Testrealm'), backend.calls)

            with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
                window.setup_controls['install_addon'].click()
            self.complete(window)
            self.assertIn('install_addon', backend.calls)
            with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
                window.setup_controls['remove_addon'].click()
            self.complete(window)
            self.assertIn('remove_addon', backend.calls)
        finally:
            window.close()

    def test_backend_reads_synthetic_file_and_delegates_sync(self):
        from qt_backend import QtBackend

        class Client:
            base = 'https://example.invalid'
            characters_path = Path('synthetic-characters.dpapi')
            session_path = Path('synthetic-session.dpapi')
            def __init__(self):
                self.calls = []
            def sync(self, text, *, skip_unchanged=False):
                self.calls.append((text, skip_unchanged))
                return {'sent': 0, 'skipped': 1, 'failed': 0}
            def vault(self, path):
                return {}

        class Settings:
            def __init__(self, client):
                self.saved = client
            def current(self):
                return 'https://example.invalid'
            def client(self, receiver):
                return self.saved

        class Preferences:
            path = ''
            def saved_file(self):
                return self.path
            def select_file(self, path):
                self.path = str(path)

        with tempfile.TemporaryDirectory() as folder:
            client = Client()
            preferences = Preferences()
            backend = QtBackend(Path(folder) / 'owned', settings=Settings(client),
                                preferences=preferences, startup=object())
            source = Path(folder) / 'GuildLevelTracker.lua'
            source.write_text('GuildLevelTrackerDB = { ["characters"] = { ["key"] = '
                              '{["name"]="Druid", ["realm"]="Realm", '
                              '["class"]="DRUID", ["level"]=19} } }', encoding='utf-8')
            records = backend.choose_savedvariables(source)
            self.assertEqual(records[0]['name'], 'Druid')
            self.assertEqual(backend.records(), records)
            with patch('qt_backend.SyncJournal.record') as journal_record:
                self.assertEqual(backend.sync(automatic=True)['skipped'], 1)
                journal_record.assert_called_once()
            self.assertEqual(client.calls[0][1], True)

    def test_synthetic_qt_to_existing_oauth_client_flow(self):
        """Real adapter and parser; fake transport, browser, vault and game file."""
        from PySide6.QtWidgets import QMessageBox
        from gui_preferences import GuiPreferences
        from qt_backend import QtBackend
        from receiver_settings import ReceiverSettings

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            profile = root / 'product-profile'
            vault = {}
            def load(path):
                return dict(vault.get(Path(path), {}))
            def save(path, data):
                vault[Path(path)] = dict(data)
            class Startup:
                def enabled(self):
                    return False
                def enable(self):
                    pass
                def disable(self):
                    pass
            settings = ReceiverSettings(profile, load=load, save=save)
            backend = QtBackend(profile, settings=settings,
                                preferences=GuiPreferences(profile), startup=Startup())
            source = root / 'GuildLevelTracker.lua'
            source.write_text('GuildLevelTrackerDB={characters={key={'
                              'name="Testhero",realm="Testrealm",class="MAGE",level=12}}}',
                              encoding='utf-8')
            backend.choose_savedvariables(source)
            synthetic_game = root / 'SyntheticWoW'
            (synthetic_game / 'Data').mkdir(parents=True)
            (synthetic_game / 'Wow.exe').write_bytes(b'MZsynthetic-fixture')
            backend.choose_installation(synthetic_game)
            self.assertEqual(backend.installation().root, synthetic_game.resolve())
            routes = []
            def sender(base, route, token, data):
                routes.append(route)
                if route == '/oauth/start':
                    login = 'L' * 43
                    return 200, {'login_id': login,
                                 'browser_url': base + '/oauth/browser?login_id=' + login}
                if route == '/oauth/handoff':
                    return 200, {'status': 'authenticated', 'login_id': 'L' * 43,
                                 'session_token': 'T' * 43, 'expires_in': 3600,
                                 'discord_user_id': '123456789'}
                if route == '/enroll':
                    return 200, {'status': 'claimed', 'name': 'Testhero',
                                 'realm': 'Testrealm', 'client_token': 'C' * 43}
                if route == '/character':
                    return 200, {'status': 'saved'}
                if route == '/registrations/unregister':
                    return 200, {'status': 'unregistered', 'name': 'Testhero', 'realm': 'Testrealm'}
                if route == '/oauth/logout':
                    return 200, {'status': 'logged_out'}
                self.fail('Unexpected route: ' + route)
            backend.client.sender = sender
            window = self.make_window(backend)
            try:
                with patch('browser_client.webbrowser.open', return_value=True):
                    window.login_button.click()
                    self.complete(window)
                self.assertEqual(backend.session_user(), '123456789')
                window.table.selectRow(0)
                with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
                    window.enroll_selected()
                self.complete(window)
                self.assertIn('Testhero|Testrealm', backend.enrolled())
                window.sync_button.click()
                self.complete(window)
                self.assertIn('/character', routes)
                window.table.selectRow(0)
                with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
                    window.unregister_selected()
                self.complete(window)
                self.assertNotIn('Testhero|Testrealm', backend.enrolled())
                window.run('Logging out', backend.logout, window.refresh)
                self.complete(window)
                self.assertIsNone(backend.session_user())
                self.assertEqual(routes.count('/oauth/start'), 1)
            finally:
                window.close()

    def test_staging_receiver_selection_is_local_and_profile_scoped(self):
        from gui_preferences import GuiPreferences
        from qt_backend import QtBackend
        from receiver_settings import ReceiverSettings

        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder) / 'qt-staging-profile'
            stored = {}
            calls = []
            def load(path):
                calls.append(('read', Path(path).name))
                return dict(stored.get(Path(path), {}))
            def save(path, value):
                calls.append(('write', Path(path).name))
                stored[Path(path)] = dict(value)
            settings = ReceiverSettings(profile, load=load, save=save)
            backend = QtBackend(profile, settings=settings, preferences=GuiPreferences(profile),
                                startup=object())
            backend.set_receiver('https://staging.example.invalid')
            self.assertEqual(backend.receiver, 'https://staging.example.invalid')
            self.assertEqual(backend.client.base, backend.receiver)
            self.assertTrue(backend.client.folder.is_relative_to(profile))
            self.assertEqual(settings.current(), backend.receiver)
            self.assertTrue(all(name == 'receiver_settings.dpapi'
                                for operation, name in calls if operation == 'write'))

    def test_explicit_staging_mode_never_selects_production_or_autostart(self):
        from qt_backend import QtBackend
        from receiver_settings import ReceiverSettings, DEFAULT_RECEIVER
        from browser_client import WorkflowError

        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder) / 'separate-staging-profile'
            saved = {}
            def load(path):
                return dict(saved.get(Path(path), {}))
            def save(path, value):
                saved[Path(path)] = dict(value)
            settings = ReceiverSettings(profile, load=load, save=save)
            with self.assertRaises(WorkflowError):
                QtBackend(profile, settings=settings, staging_receiver=DEFAULT_RECEIVER)
            with self.assertRaises(WorkflowError):
                QtBackend(profile, settings=settings,
                          staging_receiver='https://NOLOLINUX-SERVER.tailccff07.ts.net:8443')
            self.assertFalse(profile.exists())
            backend = QtBackend(profile, settings=settings,
                                staging_receiver='https://staging.example.invalid',
                                startup=object())
            self.assertEqual(backend.receiver, 'https://staging.example.invalid')
            self.assertEqual(backend.client.base, backend.receiver)
            self.assertFalse(backend.autostart())
            with self.assertRaises(WorkflowError):
                backend.set_receiver(DEFAULT_RECEIVER)
            with self.assertRaises(WorkflowError):
                backend.set_autostart(True)
            self.assertEqual(backend.receiver, 'https://staging.example.invalid')
            self.assertEqual(saved, {})

    def test_incomplete_staging_command_exits_before_gui_or_profile(self):
        import qt_client
        from receiver_settings import DEFAULT_RECEIVER
        with tempfile.TemporaryDirectory() as folder:
            local_data = Path(folder)
            existing = local_data / 'WoWForeverLevelTracker-Staging'
            existing.mkdir()
            marker = existing / 'synthetic-sentinel'
            marker.write_text('preserve', encoding='utf-8')
            cases = (
                ['--staging-receiver'], ['--staging-mode'],
                ['--staging-receiver=https://staging.example.invalid'],
                ['--staging-receiver', 'https://staging.example.invalid', '--background'],
                ['--staging-receiver', DEFAULT_RECEIVER],
                ['--staging-receiver', DEFAULT_RECEIVER.upper().replace('HTTPS', 'https')],
                ['--staging-receiver', 'http://staging.example.invalid'],
                ['--staging-receiver', 'https://staging.example.invalid/path'],
                ['--staging-receiver', 'https://synthetic-secret@staging.example.invalid'],
            )
            for arguments in cases:
                with self.subTest(arguments=arguments), \
                     patch.dict('os.environ', {'LOCALAPPDATA': folder}), \
                     patch.object(sys, 'argv', ['qt_client.py', *arguments]), \
                     patch.object(qt_client, 'QApplication') as app, \
                     patch.object(qt_client.QMessageBox, 'critical') as error_box, \
                     patch.object(qt_client.QtBackend, '__init__', return_value=None) as backend, \
                     patch.object(qt_client, 'ClientWindow') as window, \
                     patch.object(qt_client, 'SingleInstance') as instance:
                    self.assertEqual(qt_client.main(), 2)
                    app.instance.assert_called_once_with()
                    error_box.assert_called_once()
                    self.assertNotIn('synthetic-secret', str(error_box.call_args))
                    backend.assert_not_called()
                    window.assert_not_called()
                    instance.assert_not_called()
                    self.assertEqual(marker.read_text(encoding='utf-8'), 'preserve')
                    self.assertFalse((local_data / 'WoWForeverLevelTracker').exists())

            existing.rename(local_data / 'preserved-synthetic-profile')
            with patch.dict('os.environ', {'LOCALAPPDATA': folder}), \
                 patch.object(sys, 'argv', ['qt_client.py', '--staging-receiver', DEFAULT_RECEIVER]), \
                 patch.object(qt_client, 'QApplication'), \
                 patch.object(qt_client.QMessageBox, 'critical'):
                self.assertEqual(qt_client.main(), 2)
            self.assertFalse(existing.exists())
            self.assertEqual((local_data / 'preserved-synthetic-profile' / marker.name)
                             .read_text(encoding='utf-8'), 'preserve')

    def test_valid_staging_command_reaches_only_staging_backend(self):
        import qt_client
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder, \
             patch.dict('os.environ', {'LOCALAPPDATA': folder}), \
             patch.object(sys, 'argv', ['qt_client.py', '--staging-receiver',
                                       'https://staging.example.invalid']), \
             patch.object(qt_client, 'QApplication', return_value=app), \
             patch.object(qt_client.QtBackend, '__init__', return_value=None) as backend, \
             patch.object(qt_client, 'ClientWindow') as window, \
             patch.object(qt_client, 'SingleInstance') as instance, \
             patch.object(qt_client.QMessageBox, 'critical') as error_box, \
             patch.object(app, 'exec', return_value=0):
            self.assertEqual(qt_client.main(), 0)
            backend.assert_called_once_with(
                profile=Path(folder) / 'WoWForeverLevelTracker-Staging',
                staging_receiver='https://staging.example.invalid')
            window.assert_called_once()
            instance.return_value.close.assert_called_once()
            error_box.assert_not_called()
            self.assertFalse((Path(folder) / 'WoWForeverLevelTracker').exists())

    def test_timezone_command_exits_before_gui_or_profile(self):
        import qt_client
        from datetime import timedelta, tzinfo
        class Stockholm(tzinfo):
            def utcoffset(self, value):
                return timedelta(hours=1 if value.month == 1 else 2)
            def dst(self, value):
                return timedelta(0)
        for command in ('--check-timezone', '--timezone'):
            with self.subTest(command=command), \
                 patch.object(sys, 'argv', ['qt_client.py', command]), \
                 patch.object(qt_client, 'QApplication') as app, \
                 patch.object(qt_client, 'QtBackend') as backend:
                with patch('zoneinfo.ZoneInfo', return_value=Stockholm()):
                    self.assertEqual(qt_client.main(), 0)
                with patch('zoneinfo.ZoneInfo', side_effect=KeyError('missing')):
                    self.assertEqual(qt_client.main(), 2)
                app.assert_not_called()
                backend.assert_not_called()

    def test_uninstall_argument_dispatches_before_normal_client(self):
        import qt_client
        for result in (0, 1):
            with self.subTest(result=result), \
                 patch.object(sys, 'argv', ['qt_client.py', '--uninstall-options']), \
                 patch.object(qt_client, 'run_uninstall_options', return_value=result) as dialog, \
                 patch.object(qt_client, 'QtBackend') as backend, \
                 patch.object(qt_client, 'SingleInstance') as instance:
                self.assertEqual(qt_client.main(), result)
                dialog.assert_called_once_with()
                backend.assert_not_called()
                instance.assert_not_called()
        with patch.object(sys, 'argv', ['qt_client.py', '--uninstall-options', '--background']), \
             patch.object(qt_client, 'QtBackend') as backend:
            self.assertEqual(qt_client.main(), 2)
            backend.assert_not_called()

    def test_onboard_selects_setup_without_backend_operations(self):
        import qt_client
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        with patch.object(sys, 'argv', ['qt_client.py', '--onboard']), \
             patch.object(qt_client, 'QApplication', return_value=app), \
             patch.object(qt_client, 'QtBackend') as backend, \
             patch.object(qt_client, 'ClientWindow') as window_type, \
             patch.object(qt_client, 'SingleInstance') as instance, \
             patch.object(app, 'exec', return_value=0):
            self.assertEqual(qt_client.main(), 0)
            backend.assert_called_once_with(defer_profile_creation=True)
            window = window_type.return_value
            window.select_page.assert_called_once_with(1)
            window.show.assert_called_once_with()
            instance.return_value.close.assert_called_once_with()
            self.assertEqual(backend.return_value.mock_calls, [])

    def test_normal_and_background_start_keep_existing_visibility(self):
        import qt_client
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        for arguments, visible in (([], True), (['--background'], False)):
            with self.subTest(arguments=arguments), \
                 patch.object(sys, 'argv', ['qt_client.py', *arguments]), \
                 patch.object(qt_client, 'QApplication', return_value=app), \
                 patch.object(qt_client, 'QtBackend'), \
                 patch.object(qt_client, 'ClientWindow') as window_type, \
                 patch.object(qt_client, 'SingleInstance'), \
                 patch.object(app, 'exec', return_value=0):
                self.assertEqual(qt_client.main(), 0)
                window = window_type.return_value
                self.assertEqual(window.show.call_count, int(visible))
                window.select_page.assert_not_called()

    def test_onboard_backend_does_not_create_profile_until_explicit_action(self):
        from qt_backend import QtBackend
        class Settings:
            def current(self):
                return 'https://example.invalid'
            def client(self, receiver):
                return object()
        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder) / 'product-profile'
            backend = QtBackend(profile, settings=Settings(), startup=object(),
                                defer_profile_creation=True)
            self.assertTrue(backend.automatic())
            self.assertFalse(profile.exists())
            backend.set_automatic(False)
            self.assertTrue((profile / '.wlt-profile-owner').is_file())
            self.assertFalse(backend.automatic())

    def test_new_profile_defaults_are_persisted_but_existing_missing_value_stays_off(self):
        from qt_backend import QtBackend
        from gui_preferences import GuiPreferences
        from profile_data import OWNER, MARKER
        class Settings:
            def current(self):
                return 'https://example.invalid'
            def client(self, receiver):
                return object()
        with tempfile.TemporaryDirectory() as folder:
            fresh = Path(folder) / 'fresh-profile'
            first = QtBackend(fresh, settings=Settings(), startup=object())
            self.assertTrue(first.automatic())
            self.assertTrue(GuiPreferences(fresh).automatic())

            existing = Path(folder) / 'existing-profile'
            existing.mkdir()
            (existing / MARKER).write_bytes(OWNER)
            old = QtBackend(existing, settings=Settings(), startup=object())
            self.assertFalse(old.automatic())
            self.assertFalse((existing / 'gui_preferences.json').exists())

    def test_default_qt_profile_reuses_only_legacy_preferences_not_credentials(self):
        from qt_backend import QtBackend
        from profile_data import profile_root
        class Settings:
            def current(self):
                return 'https://example.invalid'
            def client(self, receiver):
                return object()
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'LOCALAPPDATA': folder}):
            old = Path(folder) / 'WoWLevelTracker'
            old.mkdir()
            preference = old / 'gui_preferences.json'
            preference.write_text('{"auto_sync":false,"saved_file":"C:/Synthetic/GuildLevelTracker.lua","wow_root":"C:/Synthetic/WoW"}', encoding='utf-8')
            credentials = old / 'oauth_characters.dpapi'
            credentials.write_bytes(b'SYNTHETIC-LEGACY-CREDENTIAL-BYTES')
            before = {item.name: item.read_bytes() for item in old.iterdir()}
            backend = QtBackend(settings=Settings(), startup=object(), defer_profile_creation=True)
            self.assertTrue(backend.legacy_profile_detected)
            self.assertFalse(backend.automatic())
            self.assertEqual(backend.preferences.saved_file(), 'C:/Synthetic/GuildLevelTracker.lua')
            self.assertFalse(profile_root().exists())
            backend.set_automatic(False)
            self.assertFalse(backend.automatic())
            self.assertEqual({item.name: item.read_bytes() for item in old.iterdir()}, before)
            self.assertEqual(credentials.read_bytes(), b'SYNTHETIC-LEGACY-CREDENTIAL-BYTES')

    def test_onboard_existing_owned_profile_is_read_only_and_foreign_profile_refused(self):
        from qt_backend import QtBackend
        from gui_preferences import GuiPreferences
        from profile_data import OWNER, MARKER
        class Settings:
            def current(self):
                return 'https://example.invalid'
            def client(self, receiver):
                return object()
        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder) / 'product-profile'
            profile.mkdir()
            (profile / MARKER).write_bytes(OWNER)
            (profile / 'gui_preferences.json').write_text('{"auto_sync":false}', encoding='utf-8')
            def snapshot():
                return {p.name: p.read_bytes() for p in profile.iterdir()}
            before = snapshot()
            QtBackend(profile, settings=Settings(), preferences=GuiPreferences(profile),
                      startup=object(), defer_profile_creation=True)
            self.assertEqual(snapshot(), before)
            for marker in (b'foreign', b'WoWForeverLevelTracker.Profile.v2-tampered'):
                with self.subTest(marker=marker):
                    (profile / MARKER).write_bytes(marker)
                    before = snapshot()
                    with self.assertRaises(ValueError):
                        QtBackend(profile, settings=Settings(), preferences=GuiPreferences(profile),
                                  startup=object(), defer_profile_creation=True)
                    self.assertEqual(snapshot(), before)
            (profile / MARKER).unlink()
            before = snapshot()
            with self.assertRaises(ValueError):
                QtBackend(profile, settings=Settings(), preferences=GuiPreferences(profile),
                          startup=object(), defer_profile_creation=True)
            self.assertEqual(snapshot(), before)

    def test_onboard_redirected_profile_is_refused_without_writes(self):
        from qt_backend import QtBackend
        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder) / 'redirected'
            with patch('qt_backend.ordinary_path', return_value=False):
                with self.assertRaises(ValueError):
                    QtBackend(profile, defer_profile_creation=True)
            self.assertFalse(profile.exists())

    def test_uninstall_dialog_requires_explicit_acceptance_and_cleanup_success(self):
        import qt_client
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        for action, expected in (('close', 1), ('reject', 1), ('accept', 0)):
            with self.subTest(action=action), patch('uninstall_options.apply_cleanup') as cleanup:
                dialog = qt_client.UninstallOptionsDialog()
                with patch.object(qt_client, 'UninstallOptionsDialog', return_value=dialog):
                    QTimer.singleShot(0, getattr(dialog, action))
                    self.assertEqual(qt_client.run_uninstall_options(), expected)
                if action == 'accept':
                    cleanup.assert_called_once_with(remove_data=False, remove_addon=False)
                else:
                    cleanup.assert_not_called()
        with patch('uninstall_options.apply_cleanup', side_effect=ValueError('synthetic failure')) as cleanup, \
             patch.object(qt_client.QMessageBox, 'critical') as error_box:
            dialog = qt_client.UninstallOptionsDialog()
            dialog.remove_data.setChecked(True)
            dialog.remove_addon.setChecked(True)
            with patch.object(qt_client, 'UninstallOptionsDialog', return_value=dialog):
                QTimer.singleShot(0, dialog.accept)
                self.assertEqual(qt_client.run_uninstall_options(), 1)
            cleanup.assert_called_once_with(remove_data=True, remove_addon=True)
            error_box.assert_called_once()
            self.assertIn('may already have completed', error_box.call_args.args[2])

    def test_uninstall_cleanup_only_invokes_explicit_product_choices(self):
        import uninstall_options
        with patch.object(uninstall_options, 'cleanup') as data, \
             patch.object(uninstall_options, 'preflight_cleanup') as data_preflight, \
             patch.object(uninstall_options, 'AddonManager') as addon, \
             patch.object(uninstall_options, 'GuiPreferences') as preferences:
            uninstall_options.apply_cleanup()
            data.assert_not_called()
            data_preflight.assert_not_called()
            addon.assert_not_called()
            preferences.assert_not_called()
            preferences.return_value.wow_root.return_value = 'C:/SyntheticWoW'
            uninstall_options.apply_cleanup(remove_data=True, remove_addon=True)
            addon.return_value.uninstall.assert_called_once_with(confirmed=True)
            addon.return_value.preflight_uninstall.assert_called_once_with()
            data_preflight.assert_called_once_with()
            data.assert_called_once_with(confirmed=True)


if __name__ == '__main__':
    unittest.main()
