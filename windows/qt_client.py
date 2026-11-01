"""Functional PySide6 client using the existing verified Windows backend."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
import time

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QApplication, QCheckBox, QFileDialog, QLabel,
    QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLineEdit, QMainWindow,
    QMenu, QMessageBox, QPushButton, QProgressBar, QSystemTrayIcon,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from product_version import (QT_APP_USER_MODEL_ID, QT_INSTANCE_NAME,
                             QT_INSTALLER_MUTEX, QT_RELEASE_VERSION)
from qt_backend import QtBackend
from qt_prototype import MainWindow, InstallationStatus, ROOT, icon_for, label, product_icon
from windows_startup import SingleInstance
from browser_client import WorkflowError


class ClientWindow(MainWindow):
    def __init__(self, backend):
        super().__init__()
        self.backend = backend
        self.setWindowIcon(product_icon())
        self.setWindowTitle(f"Pepe's Level Tracker {QT_RELEASE_VERSION}")
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.pending = None
        self.retry_count = 0
        self.retry_at = 0
        self.last_synced_text = None
        self.pending_text = None
        self.rows = []
        self.table = self.findChild(QTableWidget)
        self.table.setHorizontalHeaderItem(4, QTableWidgetItem('Registration'))
        self.path = self.findChild(QLineEdit, 'installationPath')
        self.browse = self.findChild(QPushButton, 'installationBrowse')
        self.browse.setEnabled(True)
        self.browse.clicked.connect(self.choose_installation)
        self.install_status = self.findChild(InstallationStatus, 'installationStatus')
        self.login_button = self.findChild(QPushButton, 'discordLogin')
        self.login_button.clicked.connect(self.discord_action)
        self.receiver_button = self.findChild(QPushButton, 'quietButton')
        self.receiver_button.setEnabled(True)
        self.receiver_button.clicked.connect(self.edit_receiver)
        self.auto = self.findChild(QCheckBox)
        self.auto.setObjectName('automaticSync')
        self.auto.setEnabled(True)
        self._automatic_saved = backend.automatic()
        self.auto.setChecked(self._automatic_saved)
        self.auto.toggled.connect(self.set_automatic)
        self.sync_button = next(b for b in self.findChildren(QPushButton) if b.text() == 'Sync now')
        self.sync_button.setEnabled(True)
        self.sync_button.clicked.connect(lambda: self.run('Syncing', backend.sync, self.sync_done))
        self.details_button = next(b for b in self.findChildren(QPushButton) if b.text() == 'View details')
        self.details_button.setEnabled(True)
        self.details_button.clicked.connect(self.show_details)
        self.feedback = next(x for x in self.findChildren(QLabel) if 'synchronization is inactive' in x.text())
        self.feedback.setText('Ready')
        self._configure_pages()
        self.table.itemSelectionChanged.connect(self._refresh_setup_statuses)
        self._configure_tray()
        self.refresh()
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.poll_work)
        self.poll.start(100)
        self.watch = QTimer(self)
        self.watch.timeout.connect(self.watch_file)
        self.watch.start(5000)

    def _configure_pages(self):
        settings = self.pages.widget(1)
        settings_cards = self.settings_cards
        settings_body = settings_cards['Settings'][1]
        setup_body = settings_cards['Setup'][1]
        about_body = settings_cards['About'][1]

        self.startup = QCheckBox('Start at Windows sign-in')
        self.startup.setObjectName('windowsAutostart')
        self._startup_saved = self.backend.autostart()
        self.startup.setChecked(self._startup_saved)
        if getattr(self.backend, 'staging', False):
            self.startup.setEnabled(False)
        self.startup.toggled.connect(self.set_startup)
        settings_body.addWidget(self.startup)

        settings_body.addWidget(label('SavedVariables file', 'sectionTitle'))
        self.saved_path_label = label('No file selected', 'savedVariablesPath')
        self.saved_path_label.setWordWrap(True)
        self.saved_path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        settings_body.addWidget(self.saved_path_label)
        self.choose_savedvariables = QPushButton('Choose file')
        self.choose_savedvariables.setObjectName('chooseSavedVariables')
        self.choose_savedvariables.clicked.connect(self.choose_file)
        settings_body.addWidget(self.choose_savedvariables)

        self.logout_button = QPushButton('Log out')
        self.logout_button.setObjectName('logoutDiscord')
        self.logout_button.clicked.connect(lambda: self.run('Logging out', self.backend.logout, self.refresh))
        settings_body.addWidget(self.logout_button)
        self.settings_receiver_button = QPushButton('Edit receiver')
        self.settings_receiver_button.clicked.connect(self.edit_receiver)
        settings_body.addWidget(self.settings_receiver_button)
        self.legacy_notice = label(
            'Older local preferences are reused when available. The previous profile is preserved; this Qt client does not import account credentials, so sign in again.',
            'muted')
        self.legacy_notice.setWordWrap(True)
        self.legacy_notice.setVisible(bool(getattr(self.backend, 'legacy_profile_detected', False)))
        settings_body.addWidget(self.legacy_notice)
        settings_body.addStretch(1)

        self.setup_status = {}
        self.setup_controls = {}
        self._discovery_status = ('Not checked', 'unknown')
        self._session_user = None
        self._installation = None
        self._installation_status = ('Unknown', 'unknown')
        self._saved_file_status = ('Unknown', 'unknown')
        self._enrolled_keys = None

        self.setup_login = self._add_setup_step(
            setup_body, 'discord', 'Sign in with Discord', 'Sign in',
            lambda: self.run('Discord sign-in', self.backend.login, self.refresh))
        self.setup_controls['sign_in'] = self.setup_login
        self.setup_controls['choose_installation'] = self._add_setup_step(
            setup_body, 'installation', 'Choose WoW installation',
            'Choose WoW', self.choose_installation)
        self._add_setup_step(
            setup_body, 'savedvariables', 'Choose SavedVariables', None, None,
            hint='Choose the file in Settings.')
        self.setup_controls['register'] = self._add_setup_step(
            setup_body, 'registration', 'Register selected character',
            'Register', self.enroll_selected)
        self.setup_controls['discover'] = self._add_setup_step(
            setup_body, 'discovery', 'Find WoW installations',
            'Find WoW', self.discover_installation)
        install = QPushButton('Install / update GuildLevelTracker addon…')
        install.setObjectName('installAddon')
        install.setText('Install addon')
        install.clicked.connect(self.install_addon)
        self.setup_controls['install_addon'] = self._add_setup_step(
            setup_body, 'addon_install', 'Install / update GuildLevelTracker addon',
            None, None, control=install)
        remove = QPushButton('Remove verified GuildLevelTracker addon…')
        remove.setObjectName('removeAddon')
        remove.setText('Remove addon')
        remove.clicked.connect(self.remove_addon)
        self.setup_controls['remove_addon'] = self._add_setup_step(
            setup_body, 'addon_remove', 'Remove verified GuildLevelTracker addon',
            None, None, control=remove)

        about_body.addWidget(label("Pepe's Level Tracker", 'sectionTitle'))
        about_body.addWidget(label(f'Version {QT_RELEASE_VERSION}', 'aboutVersion'))
        about_body.addWidget(label('Development client', 'muted'))
        about_body.addWidget(label('Property of: Not you', 'muted'))
        description = label(
            'Track character levels and manage verified GuildLevelTracker addon synchronization.',
            'muted')
        description.setWordWrap(True)
        about_body.addWidget(description)
        about_body.addStretch(1)

        self.setup_page = setup_body
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.character_menu)

    def _add_setup_step(self, layout, key, title, button_text, callback, *, hint=None,
                        control=None):
        row = QFrame()
        row.setObjectName('setupStep')
        row_layout = QVBoxLayout(row)
        row_layout.setContentsMargins(10, 9, 10, 9)
        row_layout.setSpacing(6)
        heading = label(title, 'setupStepTitle')
        heading.setWordWrap(True)
        row_layout.addWidget(heading)
        status = label('Unknown', 'setupStatus')
        status.setWordWrap(True)
        status.setProperty('statusKind', 'unknown')
        row_layout.addWidget(status)
        if hint:
            hint_label = label(hint, 'muted')
            hint_label.setWordWrap(True)
            row_layout.addWidget(hint_label)
        if control is None and button_text:
            control = QPushButton(button_text)
            control.setObjectName('setupAction')
            control.setMinimumHeight(44)
            control.clicked.connect(callback)
        if control is not None:
            control.setMinimumHeight(max(control.minimumHeight(), 44))
            row_layout.addWidget(control)
        layout.addWidget(row)
        self.setup_status[key] = status
        return control

    @staticmethod
    def _set_status(label_widget, text, kind):
        label_widget.setText(text)
        label_widget.setProperty('statusKind', kind)
        label_widget.style().unpolish(label_widget)
        label_widget.style().polish(label_widget)

    def _refresh_setup_statuses(self):
        if not self.setup_status:
            return
        self._set_status(self.setup_status['discord'],
                         'Signed in' if self._session_user else 'Sign in required',
                         'verified' if self._session_user else 'pending')
        self._set_status(self.setup_status['installation'], *self._installation_status)
        self._set_status(self.setup_status['savedvariables'], *self._saved_file_status)

        selected = self.selected()
        if selected is None:
            registration = ('Select a character in Overview', 'pending')
        elif self._enrolled_keys is None:
            registration = ('Unknown', 'unknown')
        elif selected['name'] + '|' + selected['realm'] in self._enrolled_keys:
            registration = ('Registered', 'verified')
        elif not self._session_user:
            registration = ('Sign in first', 'pending')
        elif self._saved_file_status[1] != 'verified':
            registration = ('Choose a readable SavedVariables file first', 'pending')
        elif len(self._enrolled_keys) >= 5:
            registration = ('Account registration limit reached', 'warning')
        else:
            registration = ('Ready to register', 'pending')
        self._set_status(self.setup_status['registration'], *registration)
        self._set_status(self.setup_status['discovery'], *self._discovery_status)

        addon_status = self._read_addon_status()
        self._set_status(self.setup_status['addon_install'], *addon_status)
        self._set_status(self.setup_status['addon_remove'], *addon_status)

    def _read_addon_status(self):
        if self._installation is None:
            return 'Choose a verified WoW installation', 'unknown'
        try:
            manager = self.backend.addon_manager()
            manager.check_path()
            if not manager.target.exists():
                return 'Not installed', 'pending'
            from bundled_addon import MANIFEST, PIN
            if manager.owned(((MANIFEST, PIN),)):
                return 'Installed (verified)', 'verified'
            return 'Unknown or modified; preserved', 'warning'
        except (OSError, ValueError, RuntimeError, AttributeError):
            return 'Unknown; could not verify safely', 'unknown'

    def _configure_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(product_icon())
        menu = QMenu(self)
        menu.addAction('Open', self.showNormal)
        menu.addAction('Pause auto sync', lambda: self.auto.setChecked(False))
        menu.addAction('Resume auto sync', lambda: self.auto.setChecked(True))
        menu.addAction('Exit', self.exit_application)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.showNormal() if reason == QSystemTrayIcon.Trigger else None)
        self.tray.show()

    def closeEvent(self, event):
        if self.tray is not None and self.tray.isVisible():
            self.hide()
            event.ignore()
        else:
            self.pool.shutdown(wait=False, cancel_futures=True)
            event.accept()

    def exit_application(self):
        if self.tray is not None:
            self.tray.hide()
        self.pool.shutdown(wait=False, cancel_futures=True)
        QApplication.instance().quit()

    def run(self, description, operation, success=None):
        if self.pending is not None:
            return
        progress = description + '…'
        self.feedback.setText(progress)
        self.sync_button.setEnabled(False)
        self.pending = (self.pool.submit(operation), success, progress)

    def poll_work(self):
        if self.pending is None or not self.pending[0].done():
            return
        future, success, progress = self.pending
        self.pending = None
        self.sync_button.setEnabled(True)
        try:
            result = future.result()
            if success:
                success(result)
            else:
                self.feedback.setText('Ready')
            if self.feedback.text() == progress:
                self.feedback.setText('Ready')
        except Exception as error:
            # Existing backend errors are user-safe; never log credentials or raw payloads.
            self.feedback.setText(str(error) if (isinstance(error, WorkflowError) or type(error).__name__ in ('SavedVariablesError', 'ValueError')) else 'Operation failed; check local setup.')
            self.retry_count = min(3, self.retry_count + 1)
            self.retry_at = time.monotonic() + (5, 15, 300)[self.retry_count - 1]

    def refresh(self, _=None):
        user = self.backend.session_user()
        self._session_user = user
        status = self.findChild(QLabel, 'status')
        status.setText('●  Signed in with Discord' if user else '●  Signed out of Discord')
        status.setStyleSheet('color: #48d752;' if user else 'color: #d7b983;')
        self.findChild(QLabel, 'characterName').setText(f'Discord user {user}' if user else 'Sign in to register characters')
        self.login_button.setText('Account' if user else 'Log in')
        self.login_button.setEnabled(True)
        try:
            installation = self.backend.installation()
            self._installation = installation
            self._installation_status = (
                ('Installation selected and verified', 'verified') if installation else
                ('No installation selected', 'pending'))
            self.install_status.set_state('found' if installation else 'unselected')
            self.path.setText(str(installation.root) if installation else '')
        except (OSError, ValueError):
            self._installation = None
            self._installation_status = ('Unknown; installation could not be verified', 'unknown')
            self.install_status.set_state('unknown')
            self.path.setText(self.backend.preferences.wow_root())
        try:
            self.findChild(QLabel, 'lastSync').setText('Last sync: ' + self.backend.journal().last_success())
        except (OSError, ValueError):
            self.findChild(QLabel, 'lastSync').setText('Last sync: unavailable')
        records_ok = True
        try:
            self.rows = self.backend.records()
        except (OSError, ValueError, RuntimeError, WorkflowError) as error:
            records_ok = False
            self.rows = []
            self.table.setRowCount(0)
            self.feedback.setText('SavedVariables unavailable; choose the file in Settings.')
        try:
            saved_file = self.backend.preferences.saved_file()
            if saved_file:
                self.saved_path_label.setText(str(saved_file))
                self._saved_file_status = (
                    ('Selected and readable', 'verified') if records_ok else
                    ('Unknown; file could not be read', 'unknown'))
            else:
                self.saved_path_label.setText('No file selected')
                self._saved_file_status = ('No file selected', 'pending')
        except (OSError, ValueError, RuntimeError):
            self.saved_path_label.setText('Unknown; choose the file again to verify it.')
            self._saved_file_status = ('Unknown; preference could not be read', 'unknown')
        try:
            self._enrolled_keys = self.backend.enrolled()
            self.render_rows(self._enrolled_keys)
        except (OSError, ValueError, RuntimeError, WorkflowError):
            self._enrolled_keys = None
            if records_ok:
                self.render_rows(None)
        self._refresh_setup_statuses()

    def discord_action(self):
        if self.backend.session_user():
            self.select_page(1)
        else:
            self.run('Discord sign-in', self.backend.login, self.refresh)

    def render_rows(self, enrolled):
        self.findChild(QLabel, 'characterCount').setText(f'{len(enrolled)} / 5 enrolled  •  {len(self.rows)} found')
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.rows))
        for row, record in enumerate(self.rows):
            klass = str(record['class']).replace('_', ' ').title()
            registration = ('Unknown' if enrolled is None else
                            ('Enrolled' if record['name'] + '|' + record['realm'] in enrolled
                             else 'Not enrolled'))
            values = (record['name'], record['realm'], klass, str(record['level']), registration)
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col in (0, 2):
                    item.setIcon(icon_for(klass))
                self.table.setItem(row, col, item)
            cell = QWidget()
            from PySide6.QtWidgets import QHBoxLayout
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(8, 0, 16, 0)
            cell_layout.addWidget(label(str(record['level']), 'levelValue'))
            bar = QProgressBar()
            bar.setRange(0, 60)
            bar.setValue(int(record['level']))
            bar.setTextVisible(False)
            bar.setFixedHeight(11)
            bar.setProperty('className', klass)
            cell_layout.addWidget(bar, 1)
            self.table.setCellWidget(row, 3, cell)
            self.table.setRowHeight(row, 56)

    def selected(self):
        row = self.table.currentRow()
        return self.rows[row] if 0 <= row < len(self.rows) else None

    def character_menu(self, position):
        record = self.selected()
        if record is None:
            return
        menu = QMenu(self)
        menu.addAction('Register selected character', self.enroll_selected)
        menu.addAction('Unregister selected character', self.unregister_selected)
        menu.exec(self.table.viewport().mapToGlobal(position))

    def enroll_selected(self):
        record = self.selected()
        if record is None:
            self.feedback.setText('Select a character first.')
            return
        if len(self.backend.enrolled()) >= 5:
            self.feedback.setText('The account already has five enrolled characters.')
            return
        if QMessageBox.question(self, 'Register character', f"Register {record['name']} @ {record['realm']}?") == QMessageBox.Yes:
            self.run('Registering', lambda: self.backend.enroll(record['name'], record['realm']), self.refresh)

    def unregister_selected(self):
        record = self.selected()
        if record is None:
            return
        question = (f"Unregister {record['name']} @ {record['realm']}?\n"
                    'The original ownership reservation remains. Re-enrollment is not supported. Game data is preserved.')
        if QMessageBox.question(self, 'Unregister character', question) == QMessageBox.Yes:
            self.run('Unregistering', lambda: self.backend.unregister(record['name'], record['realm']), self.refresh)

    def choose_installation(self):
        path = QFileDialog.getExistingDirectory(self, 'Choose World of Warcraft installation')
        if not path:
            return
        try:
            self.backend.choose_installation(path)
            self.refresh()
        except (OSError, ValueError) as error:
            self.install_status.set_state('missing')
            self.feedback.setText(str(error))

    def discover_installation(self):
        from PySide6.QtWidgets import QInputDialog
        try:
            choices = [str(item.root) for item in self.backend.discover_installations()]
        except (OSError, ValueError) as error:
            self._discovery_status = ('Unknown; discovery could not be verified', 'unknown')
            self._refresh_setup_statuses()
            self.feedback.setText(str(error))
            return
        if not choices:
            self._discovery_status = ('No verified installations found', 'pending')
            self._refresh_setup_statuses()
            self.feedback.setText('No verified installation found. Use Browse.')
            return
        self._discovery_status = (f'{len(choices)} verified installation candidate(s) found', 'verified')
        self._refresh_setup_statuses()
        selected, accepted = QInputDialog.getItem(self, 'Choose WoW installation',
                                                   'Verified candidates:', choices, 0, False)
        if accepted:
            try:
                self.backend.choose_installation(selected)
                self.refresh()
            except (OSError, ValueError) as error:
                self.feedback.setText(str(error))

    def choose_file(self):
        if self.pending is not None:
            self.feedback.setText('Wait for the current operation to finish.')
            return
        path, _ = QFileDialog.getOpenFileName(self, 'Choose GuildLevelTracker.lua', '', 'GuildLevelTracker.lua (GuildLevelTracker.lua)')
        if not path:
            return
        try:
            self.backend.choose_savedvariables(path)
            self.refresh()
        except (OSError, ValueError) as error:
            self.feedback.setText(str(error))

    def install_addon(self):
        try:
            target = self.backend.addon_manager().target
        except (OSError, ValueError) as error:
            self.feedback.setText(str(error))
            return
        if QMessageBox.question(self, 'Install product addon',
                f'Install verified GuildLevelTracker files only at {target}?\nGame files will change only after this confirmation.') == QMessageBox.Yes:
            self.run('Installing product addon', self.backend.install_addon, self._addon_install_done)

    def _addon_install_done(self, _result):
        self.feedback.setText('Verified product addon installed. Game loading is not verified.')
        self.refresh()

    def remove_addon(self):
        try:
            target = self.backend.addon_manager().target
        except (OSError, ValueError) as error:
            self.feedback.setText(str(error))
            return
        if QMessageBox.question(self, 'Remove product addon',
                f'Remove verified unchanged GuildLevelTracker files only at {target}?\nSavedVariables will remain.') == QMessageBox.Yes:
            self.run('Removing product addon', self.backend.remove_addon, self._addon_remove_done)

    def _addon_remove_done(self, _result):
        self.feedback.setText('Verified product addon removed. SavedVariables preserved.')
        self.refresh()

    def edit_receiver(self):
        if self.pending is not None:
            self.feedback.setText('Wait for the current operation to finish.')
            return
        from PySide6.QtWidgets import QInputDialog
        value, accepted = QInputDialog.getText(self, 'Private receiver', 'HTTPS receiver URL:', text=self.backend.receiver)
        if accepted and value:
            try:
                self.backend.set_receiver(value)
                self.refresh()
            except (OSError, ValueError, RuntimeError) as error:
                self.feedback.setText(str(error))

    def set_automatic(self, enabled):
        try:
            self.backend.set_automatic(enabled)
            actual = self.backend.automatic()
            if actual != enabled:
                raise OSError('Automatic sync setting did not persist')
            self._automatic_saved = actual
            return
        except (OSError, ValueError, RuntimeError):
            try:
                actual = self.backend.automatic()
            except (OSError, ValueError, RuntimeError):
                actual = self._automatic_saved
            self._automatic_saved = actual
            self.auto.blockSignals(True)
            self.auto.setChecked(actual)
            self.auto.blockSignals(False)
            self.feedback.setText(
                'Automatic sync setting could not be saved; the previous value was restored.')

    def set_startup(self, enabled):
        failed = False
        try:
            self.backend.set_autostart(enabled)
        except (OSError, ValueError, RuntimeError):
            failed = True
        try:
            actual = self.backend.autostart()
        except (OSError, ValueError, RuntimeError):
            actual = self._startup_saved
            failed = True
        self._startup_saved = actual
        self.startup.blockSignals(True)
        self.startup.setChecked(actual)
        self.startup.blockSignals(False)
        if failed or actual != enabled:
            self.feedback.setText(
                'Windows sign-in setting could not be verified; the actual value is shown.')

    def sync_done(self, result):
        self.retry_count = 0 if result['failed'] == 0 else min(3, self.retry_count + 1)
        self.retry_at = 0 if result['failed'] == 0 else time.monotonic() + (5, 15, 300)[self.retry_count - 1]
        if result['failed'] == 0 and self.pending_text is not None:
            self.last_synced_text = self.pending_text
        self.pending_text = None
        self.feedback.setText(f"Sync: {result['sent']} sent, {result['skipped']} skipped, {result['failed']} failed")
        self.refresh()

    def watch_file(self):
        if not self.auto.isChecked() or self.pending is not None or time.monotonic() < self.retry_at:
            return
        try:
            text = self.backend.file_text()
            if not self.backend.observer.observe(text) or text == self.last_synced_text:
                return
            if not self.backend.enrolled():
                return
            self.pending_text = text
            self.run('Automatic sync', lambda: self.backend.sync(automatic=True), self.sync_done)
        except (OSError, ValueError, RuntimeError, WorkflowError):
            self.feedback.setText('Automatic sync unavailable; check SavedVariables setting.')

    def show_details(self):
        QMessageBox.information(self, 'Sync details', self.feedback.text())


class UninstallOptionsDialog(QDialog):
    """Collect opt-ins only; this dialog never changes files or credentials."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle('WoW Forever Level Tracker — uninstall options')
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Optional cleanup'))
        self.remove_data = QCheckBox('Remove this app’s local settings, account credentials and logs')
        self.remove_addon = QCheckBox('Remove the verified unchanged GuildLevelTracker addon')
        layout.addWidget(self.remove_data)
        layout.addWidget(self.remove_addon)
        note = QLabel('Both are optional. SavedVariables, other addons and server registrations are preserved.')
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        proceed = buttons.addButton('Continue uninstall', QDialogButtonBox.AcceptRole)
        proceed.clicked.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def run_uninstall_options():
    """Return success only after explicit approval and successful requested cleanup."""
    try:
        set_windows_app_user_model_id()
    except OSError:
        return 1
    app = QApplication.instance() or QApplication(sys.argv)
    app.setWindowIcon(product_icon())
    dialog = UninstallOptionsDialog()
    try:
        if dialog.exec() != QDialog.Accepted:
            return 1
        from uninstall_options import apply_cleanup
        apply_cleanup(remove_data=dialog.remove_data.isChecked(),
                      remove_addon=dialog.remove_addon.isChecked())
        return 0
    except (OSError, ValueError, RuntimeError):
        QMessageBox.critical(None, 'Cleanup stopped',
                             'Requested cleanup could not be verified or completed. '
                             'Some requested cleanup may already have completed. '
                             'Unknown or modified files are preserved. Review before retrying.')
        return 1
    finally:
        dialog.close()


def reject_staging(message):
    try:
        set_windows_app_user_model_id()
    except OSError:
        return 2
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setWindowIcon(product_icon())
    QMessageBox.critical(None, "Pepe's Level Tracker", message)
    return 2


def set_windows_app_user_model_id():
    """Set a stable Windows identity before QApplication creates native windows."""
    if os.name != 'nt':
        return
    import ctypes
    result = ctypes.WinDLL('shell32', use_last_error=True).SetCurrentProcessExplicitAppUserModelID(
        QT_APP_USER_MODEL_ID)
    if result:
        raise OSError(result, 'Could not set Windows application identity')


def main():
    if sys.argv[1:] == ['--version']:
        print(QT_RELEASE_VERSION)
        return 0
    if sys.argv[1:] in (['--check-timezone'], ['--timezone']):
        try:
            from datetime import datetime, timedelta
            from zoneinfo import ZoneInfo
            stockholm = ZoneInfo('Europe/Stockholm')
            winter = datetime(2026, 1, 15, 12, tzinfo=stockholm).utcoffset()
            summer = datetime(2026, 7, 15, 12, tzinfo=stockholm).utcoffset()
            return 0 if (winter, summer) == (timedelta(hours=1), timedelta(hours=2)) else 2
        except (OSError, KeyError, ValueError):
            return 2
    if sys.argv[1:] == ['--uninstall-options']:
        return run_uninstall_options()
    onboarding = sys.argv[1:] == ['--onboard']
    background = sys.argv[1:] == ['--background']
    staging_receiver = None
    if sys.argv[1:2] == ['--staging-receiver']:
        local_data = os.environ.get('LOCALAPPDATA')
        if len(sys.argv) != 3 or not local_data or not Path(local_data).is_absolute():
            return reject_staging('Staging requires one explicit HTTPS receiver and a Windows profile.')
        try:
            staging_receiver = QtBackend._staging_origin(sys.argv[2])
        except (WorkflowError, ValueError):
            return reject_staging('Invalid staging receiver. Use a separate HTTPS origin; '
                                  'the production receiver is forbidden.')
    elif any(arg.startswith('--staging') for arg in sys.argv[1:]):
        return reject_staging('Staging requires --staging-receiver and one explicit HTTPS origin.')
    elif sys.argv[1:] not in ([], ['--onboard'], ['--background'], ['--check-ui']) and not (
            len(sys.argv) == 3 and sys.argv[1] == '--capture-ui'):
        print('Unsupported Qt client arguments.', file=sys.stderr)
        return 2
    try:
        set_windows_app_user_model_id()
    except OSError:
        return 2
    app = QApplication(sys.argv)
    app.setWindowIcon(product_icon())
    app.setStyle('Fusion')
    app.setStyleSheet((ROOT / 'windows' / 'qt_prototype.qss').read_text(encoding='utf-8'))
    if sys.argv[1:] == ['--check-ui'] or (len(sys.argv) == 3 and sys.argv[1] == '--capture-ui'):
        # Frozen smoke deliberately avoids profile creation, credentials and network.
        from PySide6.QtGui import QPixmap
        from qt_prototype import ASSETS, CLASSES, SharedArtwork
        window = MainWindow()
        window.show()
        app.processEvents()
        assets = [ASSETS / 'header' / 'back.jpeg', ASSETS / 'discord' / 'discord-logo.png',
                  ROOT / 'design' / 'references' / 'WoW_Forever_Logo.png']
        assets += [ASSETS / 'class' / f'{name.lower()}.png' for name in CLASSES]
        if any(QPixmap(str(path)).isNull() for path in assets) or SharedArtwork.pixmap is None:
            return 2
        if len(sys.argv) == 3 and not window.grab().save(sys.argv[2]):
            return 3
        window.close()
        return 0
    instance = SingleInstance(QT_INSTANCE_NAME, QT_INSTALLER_MUTEX)
    if not instance.acquire():
        return 0
    try:
        if staging_receiver is None:
            backend = QtBackend(defer_profile_creation=onboarding)
        else:
            profile = Path(os.environ['LOCALAPPDATA']) / 'WoWForeverLevelTracker-Staging'
            backend = QtBackend(profile=profile, staging_receiver=staging_receiver)
        window = ClientWindow(backend)
    except (OSError, ValueError, RuntimeError) as error:
        QMessageBox.critical(None, "Pepe's Level Tracker", str(error))
        instance.close()
        return 1
    if onboarding:
        window.select_page(1)
    if not background or window.tray is None:
        window.show()
    try:
        return app.exec()
    finally:
        instance.close()


if __name__ == '__main__':
    raise SystemExit(main())
