"""Non-secret per-user GUI preferences; never discover or substitute a file."""
import json
import os
from pathlib import Path


class GuiPreferences:
    def __init__(self, profile):
        self.path = Path(profile) / 'gui_preferences.json'

    def data(self):
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {}
        if not isinstance(data, dict) or not isinstance(data.get('saved_file', ''), str) or type(data.get('auto_sync', False)) is not bool:
            raise ValueError('Invalid SavedVariables preference; choose the file again.')
        return data

    def saved_file(self):
        return self.data().get('saved_file', '')

    def automatic(self):
        return self.data().get('auto_sync', False)

    def set_automatic(self, enabled):
        if type(enabled) is not bool:
            raise ValueError('Invalid automatic sync preference')
        self.write({**self.data(), 'auto_sync': enabled})

    def write(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, self.path)

    def select_file(self, value):
        path = Path(value)
        if path.name.lower() != 'guildleveltracker.lua' or not path.is_file():
            raise ValueError('Choose an existing GuildLevelTracker.lua file.')
        self.write({**self.data(), 'saved_file': str(path)})
        return str(path)
