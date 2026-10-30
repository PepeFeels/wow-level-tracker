"""Offline Qt binding checks. No product profile, game folder or network access."""
import sys
import tempfile
import unittest
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'windows'))


class FakePreferences:
    def wow_root(self):
        return ''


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

    def test_discord_login_account_page_and_logout_are_delegated(self):
        from PySide6.QtWidgets import QPushButton
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            window.login_button.click()
            self.complete(window)
            self.assertIn('login', backend.calls)
            self.assertIn('123456789', window.findChild(__import__('PySide6.QtWidgets', fromlist=['QLabel']).QLabel, 'characterName').text())
            window.login_button.click()
            self.assertEqual(window.pages.currentIndex(), 1)
            logout = next(b for b in window.findChildren(QPushButton) if b.text() == 'Log out of Discord')
            logout.click()
            self.complete(window)
            self.assertIn('logout', backend.calls)
            self.assertIsNone(backend.user)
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
            self.assertEqual(window.pages.count(), 4)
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
            window.pending = (Future(), None)
            with patch.object(QInputDialog, 'getText') as receiver_dialog, \
                 patch.object(QFileDialog, 'getOpenFileName') as file_dialog:
                window.edit_receiver()
                window.choose_file()
            receiver_dialog.assert_not_called()
            file_dialog.assert_not_called()
        finally:
            window.pending = None
            window.close()

    def test_setup_step_uses_existing_login_operation(self):
        from PySide6.QtWidgets import QPushButton
        backend = FakeBackend()
        window = self.make_window(backend)
        try:
            window.select_page(2)
            login = next(button for button in window.pages.widget(2).findChildren(QPushButton)
                         if button.text() == '1. Sign in with Discord')
            login.click()
            self.complete(window)
            self.assertEqual(backend.user, '123456789')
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
        with patch.object(sys, 'argv', ['qt_client.py', '--staging-receiver']):
            self.assertEqual(qt_client.main(), 2)
        with patch.object(sys, 'argv', ['qt_client.py', '--staging-mode']):
            self.assertEqual(qt_client.main(), 2)


if __name__ == '__main__':
    unittest.main()
