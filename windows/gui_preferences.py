"""Non-secret per-user GUI preferences; never discover or substitute a file."""
import json
import os
from pathlib import Path
from addon_manager import atomic_write, read_regular
from wow_detection import ordinary_path


class GuiPreferences:
    def __init__(self, profile, *, default_auto_sync=False, legacy_preferences=None):
        if type(default_auto_sync) is not bool:
            raise ValueError('Invalid automatic sync default')
        self.path = Path(profile) / 'gui_preferences.json'
        self.default_auto_sync = default_auto_sync
        self.legacy_preferences = Path(legacy_preferences) if legacy_preferences is not None else None

    @staticmethod
    def _validated(data):
        if not isinstance(data, dict) or not isinstance(data.get('saved_file', ''), str) or type(data.get('auto_sync', False)) is not bool:
            raise ValueError('Invalid SavedVariables preference; choose the file again.')
        if not isinstance(data.get('wow_root', ''), str):
            raise ValueError('Invalid WoW installation preference; choose the folder again.')
        return data

    def data(self):
        if not ordinary_path(self.path):
            raise ValueError('Linked product preferences refused')
        if not self.path.exists():
            if self.legacy_preferences is not None:
                if not ordinary_path(self.legacy_preferences):
                    raise ValueError('Linked legacy preferences refused')
                if self.legacy_preferences.exists():
                    imported = self._validated(json.loads(read_regular(self.legacy_preferences, 65536)))
                    selected = imported.get('saved_file', '')
                    if selected:
                        source = Path(selected)
                        if (source.name.lower() != 'guildleveltracker.lua' or
                                not ordinary_path(source) or (source.exists() and not source.is_file())):
                            raise ValueError('Legacy SavedVariables path is not a regular trusted file; choose it again.')
                    # Older profiles defaulted to OFF when the key was absent.
                    imported.setdefault('auto_sync', False)
                    return imported
            return {'auto_sync': True} if self.default_auto_sync else {}
        data = json.loads(read_regular(self.path, 65536))
        return self._validated(data)

    def saved_file(self):
        return self.data().get('saved_file', '')

    def wow_root(self):
        return self.data().get('wow_root', '')

    def select_installation(self, value):
        from wow_detection import validate_installation
        installation = validate_installation(value)
        self.write({**self.data(), 'wow_root': str(installation.root)})
        return installation

    def automatic(self):
        return self.data().get('auto_sync', False)

    def set_automatic(self, enabled):
        if type(enabled) is not bool:
            raise ValueError('Invalid automatic sync preference')
        self.write({**self.data(), 'auto_sync': enabled})

    def initialize_new_profile_defaults(self):
        """Persist defaults or imported non-secret preferences after explicit profile creation."""
        data = self.data()  # Validate paths/ownership before creating or writing the profile.
        if self.path.exists():
            return
        data.setdefault('auto_sync', self.default_auto_sync)
        self.write(data)

    def write(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(self.path, json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def select_file(self, value):
        path = Path(value)
        if path.name.lower() != 'guildleveltracker.lua' or not path.is_file():
            raise ValueError('Choose an existing GuildLevelTracker.lua file.')
        self.write({**self.data(), 'saved_file': str(path)})
        return str(path)
