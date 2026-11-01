"""Qt-independent bridge to the existing Windows client modules.

All network operations are explicit; construction and snapshot reads are local.
"""
import hashlib
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

import browser_client as workflow
from credential_manager import STORE
from gui_preferences import GuiPreferences
from profile_data import ensure_owned, profile_root
from wow_detection import ordinary_path
from receiver_settings import ReceiverSettings
from receiver_settings import DEFAULT_RECEIVER
from savedvariables import read_file, read_database, characters_from_database
from sync_state import StableSnapshot, SyncJournal
from wow_detection import validate_installation, discover_installations
from windows_startup import Startup
from addon_manager import AddonManager
from bundled_addon import MANIFEST, PIN
from product_version import QT_INSTALL_DIRECTORY, QT_STARTUP_VALUE


class QtBackend:
    def __init__(self, profile=None, *, settings=None, preferences=None, startup=None,
                 staging_receiver=None, defer_profile_creation=False):
        self.staging = staging_receiver is not None
        staging_origin = self._staging_origin(staging_receiver) if self.staging else None
        self.profile = Path(profile if profile is not None else profile_root())
        new_profile = not self.profile.exists()
        local_data = Path(os.environ.get('LOCALAPPDATA', str(Path.home())))
        legacy_profile = local_data / 'WoWLevelTracker'
        self.legacy_profile_detected = (
            profile is None and not self.staging and
            self.profile.resolve(strict=False) != legacy_profile.resolve(strict=False) and
            legacy_profile.is_dir() and ordinary_path(legacy_profile))
        if not defer_profile_creation or self.profile.exists():
            self.profile = ensure_owned(self.profile)
        elif not ordinary_path(self.profile):
            raise ValueError('Linked product profile refused')
        self.settings = settings or ReceiverSettings(self.profile, load=STORE.load, save=STORE.save)
        legacy_preferences = (legacy_profile / 'gui_preferences.json'
                              if self.legacy_profile_detected else None)
        self.preferences = preferences or GuiPreferences(
            self.profile, default_auto_sync=new_profile and not self.legacy_profile_detected,
            legacy_preferences=legacy_preferences)
        self._new_profile_default_pending = new_profile and preferences is None
        qt_install = local_data / 'Programs' / QT_INSTALL_DIRECTORY
        self.startup = startup or Startup(
            arguments=('--background',), install_root=qt_install,
            value_name=QT_STARTUP_VALUE, qt_mode=True)
        if self._new_profile_default_pending and not defer_profile_creation:
            self._initialize_new_profile_defaults()
        if self.staging:
            self.receiver = staging_origin
        else:
            self.receiver = self.settings.current()
        # client() reads the existing receiver-scoped profile without selecting,
        # migrating or rewriting credentials.
        self.client = self.settings.client(self.receiver)
        self.observer = StableSnapshot()

    def _ensure_profile(self):
        ensure_owned(self.profile)
        self._initialize_new_profile_defaults()

    def _initialize_new_profile_defaults(self):
        if self._new_profile_default_pending:
            self.preferences.initialize_new_profile_defaults()
            self._new_profile_default_pending = False

    def session_user(self):
        try:
            return self.client.session()['_user']
        except (workflow.WorkflowError, OSError, ValueError, RuntimeError):
            return None

    def installation(self):
        saved = self.preferences.wow_root()
        if not saved:
            return None
        return validate_installation(saved)

    def choose_installation(self, path):
        self._ensure_profile()
        return self.preferences.select_installation(path)

    def discover_installations(self):
        return discover_installations(remembered=self.preferences.wow_root())

    def records(self):
        path = self.preferences.saved_file()
        if not path:
            return []
        return characters_from_database(read_database(read_file(path)))

    def choose_savedvariables(self, path):
        text = read_file(path)
        records = characters_from_database(read_database(text))
        self._ensure_profile()
        self.preferences.select_file(path)
        self.observer = StableSnapshot()
        return records

    def file_text(self):
        path = self.preferences.saved_file()
        if not path:
            raise workflow.WorkflowError('Choose GuildLevelTracker.lua first')
        return read_file(path)

    def enrolled(self):
        data = self.client.vault(self.client.characters_path)
        return {key for key in data if not key.startswith('_')}

    def journal(self):
        key = hashlib.sha256(self.client.base.encode('utf-8')).hexdigest()
        return SyncJournal(self.profile / 'diagnostics' / key)

    def login(self):
        self._ensure_profile()
        return self.client.login()

    def logout(self):
        self._ensure_profile()
        return self.client.logout()

    def sync(self, *, automatic=False):
        text = self.file_text()
        self._ensure_profile()
        result = self.client.sync(text, skip_unchanged=automatic)
        self.journal().record(result)
        return result

    def enroll(self, name, realm):
        self._ensure_profile()
        return self.client.enroll(self.file_text(), name, realm)

    def unregister(self, name, realm):
        self._ensure_profile()
        return self.client.unregister(name, realm)

    def set_receiver(self, value):
        if self.staging:
            self._staging_origin(value)
        self._ensure_profile()
        self.client = self.settings.select(value)
        self.receiver = self.client.base

    @staticmethod
    def _staging_origin(value):
        from browser_client import endpoint
        origin = endpoint(value)
        selected = urlsplit(origin)
        production = urlsplit(DEFAULT_RECEIVER)
        if (selected.hostname.rstrip('.'), selected.port or 443) == (production.hostname, production.port or 443):
            raise workflow.WorkflowError('Production receiver is forbidden in staging mode')
        return origin

    def automatic(self):
        return self.preferences.automatic()

    def set_automatic(self, enabled):
        self._ensure_profile()
        self.preferences.set_automatic(enabled)

    def autostart(self):
        if self.staging:
            return False
        return self.startup.enabled()

    def set_autostart(self, enabled):
        if self.staging:
            raise workflow.WorkflowError('Autostart is unavailable in staging mode')
        self.startup.enable() if enabled else self.startup.disable()

    def addon_manager(self):
        root = self.preferences.wow_root()
        if not root:
            raise ValueError('Choose a verified WoW installation first')
        return AddonManager(root, MANIFEST, PIN)

    def install_addon(self):
        root = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
        payload = root / 'addon' / 'GuildLevelTracker'
        return self.addon_manager().install(payload)

    def remove_addon(self):
        return self.addon_manager().uninstall(confirmed=True)
