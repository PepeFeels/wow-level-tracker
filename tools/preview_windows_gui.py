"""SYNTHETIC OFFLINE PREVIEW ONLY. No credentials, profile files or receiver.

Run from the repository: py -3 tools/preview_windows_gui.py --help
The production constructor is deliberately never called. Layout and refresh are
inherited unchanged; only their data and action boundaries are replaced.
"""
import argparse
from contextlib import contextmanager, ExitStack
import json
from pathlib import Path
import socket
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
import gui_client as gui

DATA = Path(__file__).with_name('preview_windows_gui_data.json')
STATES = ('filled', 'first-launch', 'persisted', 'missing-file', 'signed-out',
          'signed-in', 'busy', 'receiver-expanded')


def load_data():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    if data['schema_version'] != 1 or data['purpose'] != 'offline_ui_preview_only':
        raise ValueError('Expected synthetic preview fixture')
    return data


def blocked(*args, **kwargs):
    raise RuntimeError('Synthetic preview: network, credentials and profiles are blocked')


@contextmanager
def offline_guard():
    """Process-local guards remain active throughout Tk's event loop."""
    with ExitStack() as stack:
        for target in ('socket.socket.connect', 'socket.socket.connect_ex',
                       'socket.socket.sendto', 'socket.create_connection', 'socket.getaddrinfo',
                       'webbrowser.open', 'browser_client.Client', 'browser_client.send',
                       'browser_client.load_vault', 'browser_client.save_vault',
                       'credential_vault._crypt', 'credential_vault.load_vault',
                       'credential_vault.save_vault'):
            stack.enter_context(patch(target, side_effect=blocked))
        for target in ('credential_manager.NativeCredentials', 'profile_data.ensure_owned',
                       'profile_data.cleanup', 'addon_manager.AddonManager.install',
                       'addon_manager.AddonManager.uninstall'):
            stack.enter_context(patch(target, side_effect=blocked))
        for name in ('ReceiverSettings', 'GuiPreferences', 'read_file'):
            stack.enter_context(patch.object(gui, name, side_effect=blocked))
        for name in ('Client', 'send', 'load_vault', 'save_vault'):
            stack.enter_context(patch.object(gui.workflow, name, side_effect=blocked))
        yield


def synthetic_lua(data):
    records = []
    for index, char in enumerate(data['characters']):
        fields = ','.join(f'{key}={json.dumps(char[key])}'
                          for key in ('name', 'realm', 'class', 'level'))
        records.append(f'["demo{index}"]={{{fields}}}')
    return 'GuildLevelTrackerDB={characters={' + ','.join(records) + '}}'


class MemoryEnrollment:
    characters_path = None

    def __init__(self, data, signed_out=False):
        self.enrolled = {c['name'] + '|' + c['realm']: 'SYNTHETIC_ONLY'
                         for c in data['characters'] if c['enrolled'] and not signed_out}

    def vault(self, path):
        return dict(self.enrolled)


class PreviewWindow(gui.TrackerWindow):
    def __init__(self, root, data, state='filled', visibility='Shown'):
        if state not in STATES or visibility not in data['visibility_states_to_demonstrate']:
            raise ValueError('Unsupported preview state')
        self.root, self.data, self.preview_state = root, data, state
        root.title('WoW Forever Level Tracker — SYNTHETIC OFFLINE PREVIEW')
        root.geometry('1100x720')
        self.api = gui.tk.StringVar(root, value=data['receiver']['default_url'])
        self.saved_file = gui.tk.StringVar(root, value=(data['savedvariables']['first_launch_path']
            if state == 'first-launch' else data['savedvariables']['preview_selected_path']))
        self.auto_sync = gui.tk.BooleanVar(root, value=data['auto_sync'])
        self.startup_enabled = gui.tk.BooleanVar(root, value=False)
        self.status = gui.tk.StringVar(root, value=data['preview_status'])
        self.busy = state == 'busy'
        self.startup_error = None
        self.client = MemoryEnrollment(data, state == 'signed-out')
        self.rows = {}
        self.visibility = {c['name'] + '|' + c['realm']:
                           (visibility if c['enrolled'] and state != 'signed-out' else 'Unavailable')
                           for c in data['characters']}
        self._layout()
        self.refresh()
        for item, char in self.rows.items():
            if next(c['selected'] for c in data['characters'] if c['name'] == char['name']):
                self.table.selection_set(item)
        self._draw_visibility()
        for button in self.buttons:
            button.state(['disabled'])
        # Only the in-panel editor is interactive; saving stays blocked.
        if not self.busy:
            self.change_button.state(['!disabled'])
        self.auto_check.state(['disabled'])
        if state not in ('first-launch', 'missing-file'):
            self.status.set(data['preview_status'] + ' | ' + state)
        if state == 'receiver-expanded':
            root.after_idle(self.change_receiver)

    def _file_text(self):
        if not self.saved_file.get():
            raise gui.workflow.WorkflowError('Choose the WoW SavedVariables file first.')
        if self.preview_state == 'missing-file':
            raise gui.workflow.WorkflowError(
                'Saved file no longer exists. Use Choose to select GuildLevelTracker.lua.')
        return synthetic_lua(self.data)

    def run(self, *args, **kwargs):
        # Includes inherited actions, even if invoked outside disabled widgets.
        self.status.set(self.data['preview_status'])

    def _base(self):
        raise gui.workflow.WorkflowError(self.data['preview_status'])

    def choose_installation(self):
        self.status.set(self.data['preview_status'])

    def toggle_startup(self):
        self.status.set(self.data['preview_status'])

    def save_automatic(self):
        self.status.set(self.data['preview_status'])

    def choose_profile(self):
        self.status.set(self.data['preview_status'])

    def choose_file(self):
        self.status.set(self.data['preview_status'])

    def update_visibility(self):
        pass

    def _watch_file(self):
        pass

    def save_receiver(self):
        self.receiver_error.set('Synthetic preview: receiver changes are never saved.')



def immersive_preview_type():
    from immersive_client import ImmersiveWindow
    class ImmersivePreviewWindow(PreviewWindow, ImmersiveWindow):
        def preview_only(self):
            self.status.set(self.data['preview_status'])
        find_savedvariables = preview_only
        install_addon = preview_only
        remove_addon = preview_only
        unregister = preview_only
        setup_wizard = preview_only
        connection_dialog = preview_only
    return ImmersivePreviewWindow


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', choices=STATES, default='filled')
    parser.add_argument('--visibility', choices=('Shown', 'Hidden', 'Unavailable'), default='Shown')
    parser.add_argument('--size', choices=('1403x925', '1100x720', '900x650', '850x560', '800x600'), default='1100x720')
    parser.add_argument('--dpi', type=int, choices=(100, 125, 150, 200, 225), default=100)
    parser.add_argument('--immersive', action='store_true', help='Offline Immersive Classic shell')
    parser.add_argument('--screenshots', type=Path, help='Windows only: save collapsed/expanded BMPs and exit')
    args = parser.parse_args()
    with offline_guard():
        root = gui.tk.Tk()
        try:
            root.tk.call('tk', 'scaling', (96 / 72) * args.dpi / 100)
            preview = immersive_preview_type() if args.immersive else PreviewWindow
            window = preview(root, load_data(), args.state, args.visibility)
            root.geometry(args.size)
            if args.screenshots:
                from capture_windows_gui import capture
                args.screenshots.mkdir(parents=True, exist_ok=True)
                for expanded in (False, True):
                    if window.receiver_expanded != expanded:
                        window.change_receiver()
                    root.update()
                    capture(root, args.screenshots / f"{args.size}-{args.dpi}-{'expanded' if expanded else 'collapsed'}.bmp")
            else:
                root.mainloop()
        finally:
            root.destroy()


if __name__ == '__main__':
    main()
