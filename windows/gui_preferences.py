"""Non-secret per-user GUI preferences; never discover or substitute a file."""
import json
import os
from pathlib import Path
from addon_manager import atomic_write, read_regular
from wow_detection import ordinary_path


class GuiPreferences:
    def __init__(self, profile):
        self.path = Path(profile) / 'gui_preferences.json'

    def data(self):
        if not ordinary_path(self.path):
            raise ValueError('Linked product preferences refused')
        if not self.path.exists():
            return {}
        data = json.loads(read_regular(self.path, 65536))
        if not isinstance(data, dict) or not isinstance(data.get('saved_file', ''), str) or type(data.get('auto_sync', False)) is not bool:
            raise ValueError('Invalid SavedVariables preference; choose the file again.')
        if not isinstance(data.get('wow_root', ''), str):
            raise ValueError('Invalid WoW installation preference; choose the folder again.')
        return data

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

    def write(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(self.path, json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def select_file(self, value):
        path = Path(value)
        if path.name.lower() != 'guildleveltracker.lua' or not path.is_file():
            raise ValueError('Choose an existing GuildLevelTracker.lua file.')
        self.write({**self.data(), 'saved_file': str(path)})
        return str(path)
