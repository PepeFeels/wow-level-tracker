"""Immersive Classic shell around the existing verified workflow controller.

This development UI is kept separate from legacy Build 7 entry points/profiles.
Native tray, installer and DPI acceptance remain required on Windows.
"""
import hashlib
import queue
import random
import time
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, font, messagebox, ttk

from addon_manager import AddonManager
from bundled_addon import MANIFEST, PIN
from credential_manager import STORE
from gui_client import TrackerWindow
from receiver_settings import ReceiverSettings
from sync_state import StableSnapshot, SyncJournal
from wow_detection import ordinary_path
from wow_detection import discover_installations
from windows_startup import Startup
from profile_data import ensure_owned
from product_version import VERSION
import browser_client as workflow

NAVIGATION = ('Overview', 'Settings', 'About')
SETTINGS = ('General', 'Synchronization', 'Appearance', 'Diagnostics')
COLORS = dict(background='#101B2B', panel='#1B2B3E', trim='#94713B', accent='#E9C780',
              text='#E4E9F0', secondary='#B9C5D3')


def savedvariables_candidates(game_root):
    """Bounded, read-only account discovery. Multiple matches are never guessed."""
    accounts = Path(game_root) / 'WTF' / 'Account'
    if not ordinary_path(accounts) or not accounts.is_dir():
        return []
    result = []
    for index, account in enumerate(accounts.iterdir()):
        if index >= 256:
            raise ValueError('Too many account folders; use Browse')
        path = account / 'SavedVariables' / 'GuildLevelTracker.lua'
        if ordinary_path(path) and path.is_file():
            result.append(path)
    return sorted(result)


class ImmersiveWindow(TrackerWindow):
    PROFILE_DIRECTORY = 'WoWForeverLevelTracker'
    TABLE_BG = COLORS['panel']
    TABLE_SELECTED = '#334761'
    TABLE_TEXT = COLORS['text']
    RETRY_INTERVALS = (5, 15, 45)

    def receiver_settings(self):
        return ReceiverSettings(self.profile, load=STORE.load, save=STORE.save)

    def __init__(self, root):
        ensure_owned()
        self.observer = StableSnapshot()
        super().__init__(root)
        self.startup = Startup(arguments=('--background',))
        try:
            self.startup_enabled.set(self.startup.enabled())
        except OSError:
            self.startup_enabled.set(False)
            self.status.set('Autostart status unavailable; the application remains usable.')
        self.tray = None
        try:
            from native_tray import TrayIcon
            self.tray = TrayIcon()
        except (OSError, RuntimeError):
            self.status.set('Windows tray unavailable; closing the window will exit.')
        # New product profile only; preserve explicit OFF and all legacy profiles.
        if 'auto_sync' not in self.preferences.data():
            self.preferences.set_automatic(True)
            self.auto_sync.set(True)
        self._schedule(250, self.refresh_summary)
        self._schedule(100, self.poll_tray)

    def open_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def close(self):
        if self.tray is not None:
            self.root.withdraw()
        else:
            self.exit_application()

    def exit_application(self):
        if self.tray is not None:
            self.tray.close()
            self.tray = None
        super().close()

    def poll_tray(self):
        if self.tray is not None:
            try:
                while True:
                    event = self.tray.events.get_nowait()
                    if event == 'open':
                        self.open_window()
                    elif event == 'menu':
                        menu = tk.Menu(self.root, tearoff=False)
                        menu.add_command(label='Open', command=self.open_window)
                        menu.add_command(label='Exit', command=self.exit_application)
                        try:
                            menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
                        finally:
                            menu.grab_release()
                            menu.destroy()
            except queue.Empty:
                pass
            state = ('syncing' if self.busy else 'disabled' if not self.auto_sync.get()
                     else 'error' if getattr(self, 'sync_error', False)
                     else 'active' if self.saved_file.get() and self.rows and self.last_success.get() != 'Never'
                     else 'waiting')
            try:
                self.tray.set_state(state)
            except OSError:
                self.tray.close()
                self.tray = None
                self.open_window()
                self.status.set('Tray connection lost. The application remains visible.')
        self._schedule(200, self.poll_tray)

    def _layout(self):
        super()._layout()
        self.root.minsize(850, 560)
        style = ttk.Style(self.root)
        c = COLORS
        style.configure('.', background=c['background'], foreground=c['text'])
        style.configure('Card.TFrame', background=c['panel'], bordercolor=c['trim'])
        style.configure('Panel.TLabel', background=c['panel'], foreground=c['text'])
        style.configure('Muted.TLabel', background=c['panel'], foreground=c['secondary'])
        for name in ('Stats.TFrame', 'Stats.TLabel'):
            style.configure(name, background=c['panel'], foreground=c['secondary'])
        style.configure('TEntry', fieldbackground=c['background'], foreground=c['text'])
        style.map('TEntry', fieldbackground=[('readonly', c['background'])],
                  foreground=[('readonly', c['text'])])
        for name in ('TButton', 'Quiet.TButton', 'Primary.TButton'):
            style.configure(name, background=c['panel'], foreground=c['accent'], bordercolor=c['trim'])
            style.map(name, background=[('active', '#334761')],
                      foreground=[('disabled', c['secondary']), ('!disabled', c['accent'])])
        style.configure('Treeview', background=c['panel'], fieldbackground=c['panel'], foreground=c['text'])
        style.configure('Treeview.Heading', background=c['background'], foreground=c['accent'])
        style.map('Treeview', background=[('selected', self.TABLE_SELECTED)],
                  foreground=[('selected', c['text'])])
        self.viewport.configure(background=c['background'])
        self.root.configure(background=c['background'])
        heading = 'Cinzel' if 'Cinzel' in font.families(self.root) else 'Georgia'
        style.configure('Heading.TLabel', font=(heading, 18, 'bold'), foreground=c['accent'])
        self.overview = self.viewport.master
        self.sidebar = ttk.Frame(self.root, padding=8)
        self.sidebar.pack(side='left', fill='y', before=self.overview)
        self.last_success = tk.StringVar(value='Never')
        self.connection_status = tk.StringVar(value='SIGN IN')
        for name in NAVIGATION:
            ttk.Button(self.sidebar, text=name, command=lambda page=name: self.show_page(page)).pack(fill='x', pady=4)
        ttk.Label(self.sidebar, textvariable=self.connection_status).pack(pady=(20, 6))
        ttk.Button(self.sidebar, text='Discord', command=self.connection_dialog).pack(fill='x')
        ttk.Label(self.sidebar, text='Last successful sync', wraplength=130).pack(pady=(20, 4))
        ttk.Label(self.sidebar, textvariable=self.last_success, wraplength=130).pack()
        ttk.Button(self.sidebar, text='View details', command=self.show_diagnostics).pack(fill='x', pady=8)
        ttk.Button(self.sidebar, text='Setup', command=self.setup_wizard).pack(fill='x')
        self.settings_page = ttk.Frame(self.root, padding=16)
        self.settings_tabs = ttk.Notebook(self.settings_page)
        self.settings_tabs.pack(fill='both', expand=True)
        self.settings_sections = {}
        for name in SETTINGS:
            panel = ttk.Frame(self.settings_tabs, padding=16)
            self.settings_tabs.add(panel, text=name)
            self.settings_sections[name] = panel
        general = self.settings_sections['General']
        ttk.Checkbutton(general, text='Start at Windows sign-in', variable=self.startup_enabled,
                        command=self.toggle_startup).pack(anchor='w')
        ttk.Button(general, text='Choose WoW installation', command=self.choose_installation).pack(anchor='w', pady=8)
        ttk.Button(general, text='Install / update bundled addon', command=self.install_addon).pack(anchor='w', pady=8)
        ttk.Button(general, text='Remove verified addon…', command=self.remove_addon).pack(anchor='w', pady=8)
        sync = self.settings_sections['Synchronization']
        ttk.Checkbutton(sync, text='Automatic synchronization', variable=self.auto_sync,
                        command=self.save_automatic).pack(anchor='w')
        ttk.Button(sync, text='Browse SavedVariables', command=self.choose_file).pack(anchor='w', pady=8)
        ttk.Button(sync, text='Find SavedVariables', command=self.find_savedvariables).pack(anchor='w', pady=8)
        ttk.Button(sync, text='Sync now', command=self.sync).pack(anchor='w', pady=8)
        ttk.Button(sync, text='Unregister selected character…', command=self.unregister).pack(anchor='w', pady=8)
        ttk.Label(self.settings_sections['Appearance'], text='Immersive Classic / Classic Navy',
                  style='Heading.TLabel').pack(anchor='w')
        ttk.Label(self.settings_sections['Appearance'], text='Character table • Segoe UI • Cinzel when installed',
                  wraplength=400).pack(anchor='w', pady=8)
        ttk.Label(self.settings_sections['Diagnostics'], textvariable=self.status,
                  wraplength=420).pack(anchor='w')
        ttk.Label(self.settings_sections['Diagnostics'], text='Logs contain fixed sync counts and timestamps only. '
                  'SavedVariables is read-only. WoW may need /reload or logout to save.',
                  wraplength=420).pack(anchor='w', pady=8)
        self.about_page = ttk.Frame(self.root, padding=24)
        ttk.Label(self.about_page, text='WoW Forever Level Tracker', style='Heading.TLabel').pack(anchor='w')
        ttk.Label(self.about_page, text=f'Immersive Classic • {VERSION} development\n'
                  'Windows acceptance and signed updates are pending.', wraplength=420).pack(anchor='w', pady=12)
        self.root.bind('<Alt-o>', lambda e: self.show_page('Overview'))
        self.root.bind('<Alt-s>', lambda e: self.show_page('Settings'))

    def show_page(self, name):
        for panel in (self.overview, self.settings_page, self.about_page):
            panel.pack_forget()
        panel = {'Overview': self.overview, 'Settings': self.settings_page, 'About': self.about_page}[name]
        panel.pack(side='left', fill='both', expand=True)

    def show_diagnostics(self):
        self.show_page('Settings')
        self.settings_tabs.select(self.settings_sections['Diagnostics'])

    def refresh_summary(self):
        try:
            if self.client:
                self.last_success.set(self.journal().last_success())
                self.client.session()
                self.connection_status.set('SIGNED IN')
        except (workflow.WorkflowError, OSError, ValueError, RuntimeError):
            self.connection_status.set('SIGN IN')
        self._schedule(5000, self.refresh_summary)

    def journal(self):
        key = hashlib.sha256(self.client.base.encode('utf-8')).hexdigest()
        return SyncJournal(self.profile / 'diagnostics' / key)

    def run(self, label, operation, success=None):
        def guarded_operation():
            try:
                return operation()
            except (workflow.WorkflowError, OSError, ValueError, RuntimeError):
                self.sync_error = True
                raise
        def finish(result):
            self.sync_error = False
            if isinstance(result, dict) and set(result) == {'sent', 'skipped', 'failed'}:
                self.sync_error = result['failed'] > 0
                self.journal().record(result)
                self.last_success.set(self.journal().last_success())
            return success(result) if success else str(result)
        return super().run(label, guarded_operation, finish)

    def _file_text(self):
        snapshot = getattr(self, '_watch_text', None)
        return snapshot if snapshot is not None else super()._file_text()

    def _watch_file(self):
        if self.client and time.monotonic() < self.client.retry_not_before:
            self.status.set('Receiver requested a pause; waiting before retry…')
            self._schedule(5000, self._watch_file)
            return
        if time.monotonic() < getattr(self, 'retry_at', 0):
            self._schedule(5000, self._watch_file)
            return
        previous_retry = getattr(self, 'retry_at', 0)
        if self.auto_sync.get() and self.saved_file.get() and not self.busy:
            try:
                text = super()._file_text()
                workflow.characters_from_database(workflow.read_database(text))
                if not self.observer.observe(text):
                    self.status.set('Waiting for SavedVariables to finish saving…')
                    self._schedule(5000, self._watch_file)
                    return
                self._watch_text = text
            except (workflow.WorkflowError, OSError, ValueError):
                self.observer = StableSnapshot()
                self.sync_error = True
        try:
            super()._watch_file()
            if getattr(self, 'retry_at', 0) > previous_retry:
                self.retry_at += random.uniform(0, 1)
        finally:
            self._watch_text = None

    def connection_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title('Discord')
        dialog.transient(self.root)
        dialog.grab_set()
        ttk.Label(dialog, textvariable=self.connection_status, style='Heading.TLabel').pack(padx=24, pady=16)
        ttk.Button(dialog, text='SIGN IN', command=self.login).pack(padx=24, pady=8)
        ttk.Button(dialog, text='Log out', command=self.logout).pack(padx=24, pady=8)
        ttk.Button(dialog, text='Close', command=dialog.destroy).pack(padx=24, pady=8)

    def enroll(self):
        try:
            char = self.selected()
        except workflow.WorkflowError as error:
            self.status.set(str(error))
            return
        if messagebox.askyesno('Register character',
                f"Register {char['name']} @ {char['realm']}, level {char['level']}?\n"
                'Only this explicitly selected character will be registered.', parent=self.root):
            super().enroll()

    def unregister(self):
        try:
            char, client = self.selected(), self._base()
        except workflow.WorkflowError as error:
            self.status.set(str(error))
            return
        if messagebox.askyesno('Unregister character',
                f"Unregister {char['name']} @ {char['realm']}?\n"
                'The original ownership reservation remains. Re-enrollment is not currently supported. '
                'Game data is preserved.', parent=self.root):
            self.run('Waiting for server acknowledgement…',
                     lambda: client.unregister(char['name'], char['realm']),
                     lambda _: 'Character unregistered by server.')

    def find_savedvariables(self):
        try:
            game = self.preferences.wow_root()
            if not game:
                installations = discover_installations()
                if len(installations) == 1 and messagebox.askyesno('Use WoW installation?',
                        str(installations[0].root), parent=self.root):
                    game = str(self.preferences.select_installation(installations[0].root).root)
                elif len(installations) > 1:
                    self.choose_installation()
                    return
            paths = savedvariables_candidates(game) if game else []
            if len(paths) != 1:
                self.status.set('Choose an account/file with Browse.' if paths else 'No file found; use Browse.')
                self.choose_file()
                return
            # Discovery previews the path; explicit selection is still required.
            if messagebox.askyesno('Use SavedVariables?', str(paths[0]), parent=self.root):
                workflow.characters_from_database(workflow.read_database(workflow.read_file(paths[0])))
                self.saved_file.set(self.preferences.select_file(paths[0]))
                self.refresh()
        except (OSError, ValueError) as error:
            self.status.set(str(error))

    def addon_manager(self):
        root = self.preferences.wow_root()
        if not root:
            raise ValueError('Choose and confirm a WoW installation first.')
        return AddonManager(root, MANIFEST, PIN)

    def install_addon(self):
        try:
            manager = self.addon_manager()
            if getattr(sys, 'frozen', False):
                payload = Path(sys.executable).parent / 'addon' / 'GuildLevelTracker'
            else:
                payload = Path(__file__).resolve().parents[1] / 'addon' / 'GuildLevelTracker'
            if not messagebox.askyesno('Install bundled addon', str(manager.target) +
                    '\nInstall verified product files only? Reload/logout may be needed in-game.', parent=self.root):
                return
            self.run('Installing verified addon files…', lambda: manager.install(payload),
                     lambda _: 'Addon files installed. Game loading is not verified; reload/logout may be needed.')
        except (OSError, ValueError) as error:
            self.status.set(str(error))

    def remove_addon(self):
        try:
            manager = self.addon_manager()
            if messagebox.askyesno('Remove verified addon', str(manager.target) +
                    '\nRemove only verified unchanged addon files? SavedVariables will remain.', parent=self.root):
                self.run('Removing verified addon files…', lambda: manager.uninstall(confirmed=True),
                         lambda _: 'Verified addon removed. SavedVariables preserved.')
        except (OSError, ValueError) as error:
            self.status.set(str(error))

    def setup_wizard(self):
        dialog = tk.Toplevel(self.root)
        dialog.title('Setup: Discord → SavedVariables → Register')
        dialog.transient(self.root)
        dialog.grab_set()
        step = self.preferences.data().get('setup_step', 0)
        if type(step) is not int or not 0 <= step <= 2:
            step = 0
        if step:
            try:
                self._base().session()
            except (OSError, ValueError, RuntimeError, workflow.WorkflowError):
                step = 0
        frame = ttk.Frame(dialog, padding=24)
        frame.pack(fill='both', expand=True)
        label = ttk.Label(frame, wraplength=420)
        label.pack(pady=8)
        action = ttk.Button(frame)
        action.pack(pady=8)
        game_choice = ttk.Button(frame, text='Choose WoW folder', command=self.choose_installation)
        addon = ttk.Button(frame, text='Install / update bundled addon', command=self.install_addon)
        choice = ttk.Combobox(frame, state='readonly', width=44)
        choices = {}
        def select_character(event=None):
            item = choices.get(choice.get())
            if item is not None and item in self.rows:
                self.table.selection_set(item)
                self.table.focus(item)
        choice.bind('<<ComboboxSelected>>', select_character)
        def register():
            if choice.get() not in choices:
                self.status.set('Choose a character preview in this setup window first.')
                return
            select_character()
            self.enroll()
        def save():
            self.preferences.write({**self.preferences.data(), 'setup_step': step})
        def render():
            label.configure(text=('1. Sign in with Discord. Continue verifies your session.',
                                  '2. Choose WoW and install the bundled addon if needed. '
                                  'Find or Browse to SavedVariables after /reload or logout. No path is guessed.',
                                  '3. Select a character in Overview and register after confirming its preview.')[step])
            action.configure(text=('SIGN IN', 'Find SavedVariables', 'Select and register')[step],
                             command=(self.login, self.find_savedvariables, register)[step])
            if step == 2:
                choices.clear()
                choices.update({f"{c['name']} @ {c['realm']} — level {c['level']}": item
                                for item, c in self.rows.items()})
                choice.configure(values=list(choices))
                choice.set('')
                choice.pack(pady=8)
            else:
                choice.pack_forget()
            if step == 1:
                game_choice.pack(pady=8)
                addon.pack(pady=8)
            else:
                game_choice.pack_forget()
                addon.pack_forget()
        def advance():
            nonlocal step
            try:
                self._base().session()
                if step >= 1:
                    records = workflow.characters_from_database(workflow.read_database(self._file_text()))
                    if not records:
                        raise ValueError('No characters found; save the game snapshot first.')
                if step == 2:
                    char = self.selected()
                    if char['name'] + '|' + char['realm'] not in self.client.vault(self.client.characters_path):
                        raise ValueError('Register the selected character and wait for server acknowledgement.')
                    self.preferences.write({**self.preferences.data(), 'setup_complete': True, 'setup_step': 2})
                    dialog.destroy()
                    return
                step += 1
                save()
                render()
            except (OSError, ValueError, RuntimeError, workflow.WorkflowError) as error:
                self.status.set(str(error))
        ttk.Button(frame, text='Verify and continue', command=advance).pack(pady=8)
        def back():
            nonlocal step
            step = max(0, step - 1)
            save()
            render()
        ttk.Button(frame, text='Back', command=back).pack(pady=8)
        ttk.Label(frame, textvariable=self.status, wraplength=420).pack(pady=8)
        def later():
            save()
            dialog.destroy()
        ttk.Button(frame, text='Save & continue later', command=later).pack(pady=8)
        dialog.protocol('WM_DELETE_WINDOW', later)
        render()
