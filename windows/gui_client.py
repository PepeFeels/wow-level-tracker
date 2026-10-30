"""Small native Windows UI for the isolated WoW Forever receiver client."""
import hashlib
import time
import json
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

import browser_client as workflow
from gui_preferences import GuiPreferences
from product_version import VERSION, PRODUCT_NAME
from wow_detection import discover_installations, preselected
from gui_art import class_icon, crest, action_icon, CLASSES
from gui_table import TableCells
from savedvariables import read_file
from windows_startup import Startup, SingleInstance
from receiver_settings import ReceiverSettings, DEFAULT_RECEIVER
from install_selection import DEFAULT_WOW_ROOT, expected_savedvariables_example



def read_public(value):
    if value is None:
        return set()
    if not isinstance(value, str):
        raise ValueError("Invalid stored visibility format")

    decoded = json.loads(value)

    if not isinstance(decoded, list):
        raise ValueError("Invalid stored visibility entries")

    if any(not isinstance(item, str) for item in decoded):
        raise ValueError("Invalid stored visibility entries")

    if len(decoded) != len(set(decoded)):
        raise ValueError("Duplicate visibility entries")

    return set(decoded)


def write_public(values):
    if any(not isinstance(item, str) for item in values):
        raise ValueError("Invalid visibility entries")

    return json.dumps(
        sorted(values),
        separators=(",", ":")
    )


class TrackerWindow:
    PROFILE_DIRECTORY = 'WoWLevelTracker'

    def receiver_settings(self):
        return ReceiverSettings(self.profile)

    def __init__(self, root):
        self.root = root
        self.root.title(f'{PRODUCT_NAME} {VERSION}')
        self.root.geometry('1100x720')
        self._closed = False
        self._after_ids = set()
        self.root.bind('<Destroy>', self._cancel_after, add='+')
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.profile = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / self.PROFILE_DIRECTORY
        self.settings = self.receiver_settings()
        self.preferences = GuiPreferences(self.profile)
        self.api = tk.StringVar(value=DEFAULT_RECEIVER)
        self.saved_file = tk.StringVar()
        self.auto_sync = tk.BooleanVar(value=False)
        self.startup_enabled = tk.BooleanVar(value=False)
        self.startup = Startup()
        try:
            self.startup_enabled.set(self.startup.enabled())
        except OSError:
            pass
        self.status = tk.StringVar(value='Select a SavedVariables file to begin.')
        self.busy = False
        self.events = queue.Queue()
        self.client = None
        self.visibility = {}
        self.rows = {}
        self.last_mtime = None
        self.startup_error = None
        try:
            receiver = self.settings.current()
            self.client = self.settings.select(receiver)
            self.api.set(receiver)
        except (OSError, ValueError, RuntimeError, workflow.WorkflowError) as error:
            self.startup_error = f'Cannot load receiver profile: {error}'
        self._layout()
        if self.startup_error:
            self.status.set(self.startup_error)
        try:
            self.saved_file.set(self.preferences.saved_file())
            self.auto_sync.set(self.preferences.automatic())
        except (OSError, ValueError) as error:
            self.status.set(f'Cannot load SavedVariables setting: {error}')
        self.refresh()
        self._schedule(150, self.update_visibility)
        self._schedule(100, self._poll)
        self._schedule(5000, self._watch_file)

    def _schedule(self, delay, callback):
        if self._closed:
            return None
        pending = {}

        def invoke():
            identifier = pending.get('identifier')
            if identifier is not None:
                self._after_ids.discard(identifier)
            if not self._closed:
                callback()

        identifier = self.root.after(delay, invoke)
        pending['identifier'] = identifier
        self._after_ids.add(identifier)
        return identifier

    def _cancel_after(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        self._closed = True
        for identifier in tuple(self._after_ids):
            try:
                self.root.after_cancel(identifier)
            except tk.TclError:
                pass
        self._after_ids.clear()

    def close(self):
        self._cancel_after()
        self.root.destroy()

    @staticmethod
    def _flow_buttons(frame, buttons, width, max_columns):
        # Requested sizes include the current font, theme padding and Tk DPI scale.
        columns = 1
        for candidate in range(max_columns, 0, -1):
            required = sum(max(button.winfo_reqwidth() for button in buttons[column::candidate]) + 8
                           for column in range(candidate))
            if required <= width:
                columns = candidate
                break
        for column in range(max_columns):
            frame.columnconfigure(column, weight=1 if column < columns else 0,
                                  uniform='')
        for index, button in enumerate(buttons):
            button.grid(row=index // columns, column=index % columns,
                        sticky='ew', padx=4, pady=3)

    @staticmethod
    def _wrap_to_width(label, width):
        width = max(1, width)
        if int(label.cget('wraplength')) != width:
            label.configure(wraplength=width)

    def _layout(self):
        bg, ink, muted = '#F3EBD8', '#302619', '#706047'
        self.root.configure(background=bg)
        self.root.minsize(800, 600)
        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('.', font=('Segoe UI', 10), background=bg, foreground=ink)
        style.configure('Card.TFrame', background='white', bordercolor='#BAA57A',
                        relief='solid', borderwidth=1)
        style.configure('Panel.TLabel', background='white')
        style.configure('Muted.TLabel', background='white', foreground=muted)
        style.configure('Stats.TFrame', background='#E8DABD')
        style.configure('Stats.TLabel', background='#E8DABD', foreground=muted)
        style.configure('TEntry', padding=8, fieldbackground='white', bordercolor='#BAA57A')
        style.configure('TButton', padding=(10, 10), background='white',
                        bordercolor='#BAA57A', foreground=ink)
        style.map('TButton', background=[('active', '#EFE1BF')],
                  foreground=[('disabled', '#94A3B8')])
        for name, color in (('Primary', '#785322'), ('Discord', '#5865F2')):
            style.configure(name + '.TButton', background=color, foreground='white')
            style.map(name + '.TButton', background=[('disabled', '#CBD5E1'), ('active', '#604019')],
                      foreground=[('disabled', '#706047'), ('!disabled', 'white')])
        style.configure('Quiet.TButton', padding=(6, 6), background='white',
                        foreground=muted, borderwidth=0)
        style.configure('Danger.TButton', foreground='#DC2626')
        style.map('Danger.TButton', foreground=[('disabled', '#94A3B8'), ('!disabled', '#DC2626')])
        scale = float(self.root.tk.call('tk', 'scaling')) / (96 / 72)
        self.ui_scale = scale
        style.configure('Treeview', rowheight=round(68 * scale), font=('Segoe UI', 11),
                        background='white', fieldbackground='white', bordercolor='#BAA57A')
        style.configure('Treeview.Heading', font=('Segoe UI', 11), background='#F3EBD8',
                        padding=(8, round(10 * scale)), relief='flat')
        style.map('Treeview', background=[('selected', '#E7D4A4')], foreground=[('selected', ink)])
        # Keep actions/status outside the upper viewport. At normal sizes
        # only the table scrolls; the canvas is a minimum-height fallback.
        shell = ttk.Frame(self.root)
        shell.pack(fill='both', expand=True)
        shell.rowconfigure(0, weight=1)
        shell.columnconfigure(0, weight=1)
        self.viewport = tk.Canvas(shell, background=bg, highlightthickness=0, width=1, height=1)
        self.viewport.grid(row=0, column=0, sticky='nsew')
        vertical = ttk.Scrollbar(shell, orient='vertical', command=self.viewport.yview)
        self.viewport.configure(yscrollcommand=vertical.set)
        outer = ttk.Frame(self.viewport, padding=(20, 16))
        content = self.viewport.create_window(0, 0, window=outer, anchor='nw')
        def resize_content(event=None):
            width = self.viewport.winfo_width()
            # Compact styling follows the window/DPI, independently of the
            # content grid's natural minimum and allocated height.
            compact = self.root.winfo_height() < round(800 * scale)
            row_height = round((40 if compact else 68) * scale)
            if getattr(self, '_compact_layout', None) != compact:
                self._compact_layout = compact
                style.configure('Treeview', rowheight=row_height)
                style.configure('Treeview.Heading', padding=(8, round((6 if compact else 10) * scale)))
                outer.configure(padding=(12, 8, 12, 0) if compact else (20, 16, 20, 0))
                header.grid_configure(pady=(0, 8 if compact else 16))
                server.configure(padding=10 if compact else 14)
                separator.grid_configure(pady=6 if compact else 12)
                card.configure(padding=8 if compact else 12)
                card.grid_configure(padx=0, pady=0)
                characters_title.grid_configure(pady=(0, 6 if compact else 12))
                schedule_resize()
                self.cells.schedule()
                return
            # Header/connection keep their natural height in one content grid;
            # only Characters expands. The canvas scrolls this grid only when
            # its measured minimum cannot fit, without feeding allocated sizes
            # back into geometry requests.
            height = max(self.viewport.winfo_height(), outer.winfo_reqheight())
            self.viewport.itemconfigure(content, width=width, height=height)
            self.viewport.configure(scrollregion=(0, 0, width, height))
            if height > self.viewport.winfo_height():
                vertical.grid(row=0, column=1, sticky='ns')
            else:
                vertical.grid_remove()
                self.viewport.yview_moveto(0)
        # Defer until all children exist and Tk has measured wrapped labels.
        def schedule_resize(event=None):
            if not getattr(self, '_resize_pending', False):
                self._resize_pending = True
                self.root.after_idle(apply_resize)

        def apply_resize():
            self._resize_pending = False
            resize_content()

        self.viewport.bind('<Configure>', schedule_resize)
        outer.bind('<Configure>', schedule_resize)
        shell.bind('<Configure>', schedule_resize)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(2, weight=1)
        header = ttk.Frame(outer)
        header.grid(row=0, column=0, sticky='ew', pady=(0, 16))
        header.columnconfigure(1, weight=1)
        brand = crest(header, scale=scale)
        brand.grid(row=0, column=0, rowspan=2, padx=(0, 20))
        title = ttk.Label(header, text='WoW Forever Level Tracker',
                          font=('Segoe UI', 28, 'bold'), wraplength=1)
        title.grid(row=0, column=1, sticky='ew')
        title.bind('<Configure>', lambda e: self._wrap_to_width(title, e.width))
        subtitle = ttk.Label(header, text='Private character sync  •  up to five enrolled characters per Discord user',
                             foreground=muted, wraplength=1)
        subtitle.grid(row=1, column=1, sticky='ew', pady=(4, 0))
        subtitle.bind('<Configure>', lambda e: self._wrap_to_width(subtitle, e.width))
        stats = ttk.Frame(header, style='Stats.TFrame', padding=(16, 12))
        stats.grid(row=0, column=2, rowspan=2, padx=(16, 0), sticky='ns')
        self.counts = tk.StringVar(value='—')
        self.stats_icon = action_icon(self.root, 'users', round(34 * scale), '#706047')
        ttk.Label(stats, image=self.stats_icon, style='Stats.TLabel').grid(row=0, column=0, rowspan=2, padx=(0, 14))
        ttk.Label(stats, text='—   MEMBERS', style='Stats.TLabel').grid(row=0, column=1, sticky='w')
        ttk.Label(stats, textvariable=self.counts, style='Stats.TLabel',
                  font=('Segoe UI', 12, 'bold')).grid(row=1, column=1, sticky='w', pady=(5, 0))
        def compact_header(event):
            if event.width < 1120 * scale:
                title.configure(font=('Segoe UI', 20, 'bold'))
            else:
                title.configure(font=('Segoe UI', 28, 'bold'))
        header.bind('<Configure>', compact_header)
        server = ttk.Frame(outer, style='Card.TFrame', padding=14)
        server.grid(row=1, column=0, sticky='ew', pady=(0, 12))
        server.columnconfigure(0, weight=1)
        top = ttk.Frame(server, style='Card.TFrame', borderwidth=0)
        top.grid(row=0, column=0, sticky='ew')
        top.columnconfigure(0, weight=1)
        self.icons = {name: action_icon(self.root, name, round(18 * scale), color)
                      for name, color in (('connection', '#785322'), ('edit', muted), ('info', muted),
                          ('discord', 'white'), ('copy', ink), ('folder', muted), ('users', ink),
                          ('enroll', 'white'), ('sync', '#51432F'), ('eye', '#785322'),
                          ('rotate', '#51432F'), ('revoke', '#DC2626'), ('logout', '#51432F'))}
        ttk.Label(top, text='Connection', image=self.icons['connection'], compound='left',
                  style='Panel.TLabel', font=('Segoe UI', 12, 'bold'), padding=(0, 0, 12, 0)).grid(row=0, column=0, sticky='w')
        self.buttons = []
        self.receiver_expanded = False
        self.change_button = ttk.Button(top, text='Edit private receiver', image=self.icons['edit'],
            compound='left', style='Quiet.TButton', command=self.change_receiver)
        self.change_button.grid(row=0, column=1, padx=(8, 12))
        self.login_button = ttk.Button(top, text='Sign in with Discord', image=self.icons['discord'],
            compound='left', style='Discord.TButton', command=self.login)
        self.login_button.grid(row=0, column=2)
        self.buttons.extend((self.change_button, self.login_button))
        def connection_flow(event):
            required = sum(w.winfo_reqwidth() for w in top.winfo_children()) + 24
            self.login_button.grid(row=1 if required > event.width else 0,
                                   column=1 if required > event.width else 2,
                                   columnspan=2 if required > event.width else 1,
                                   sticky='e', pady=(6, 0) if required > event.width else 0)
        top.bind('<Configure>', connection_flow)
        self.receiver_editor = ttk.Frame(server, style='Card.TFrame', borderwidth=0)
        self.receiver_editor.columnconfigure(1, weight=1)
        self.receiver_value = tk.StringVar(value=self.api.get())
        self.receiver_error = tk.StringVar()
        ttk.Label(self.receiver_editor, text='HTTPS address', style='Panel.TLabel').grid(row=0, column=0, padx=(0, 12))
        self.receiver_entry = ttk.Entry(self.receiver_editor, textvariable=self.receiver_value, width=1)
        self.receiver_entry.grid(row=0, column=1, sticky='ew')
        copy = ttk.Button(self.receiver_editor, text='Copy', image=self.icons['copy'], compound='left', command=self.copy_receiver)
        copy.grid(row=0, column=2, padx=8)
        save = ttk.Button(self.receiver_editor, text='Save receiver', command=self.save_receiver)
        save.grid(row=0, column=3)
        self.buttons.extend((copy, save))
        receiver_error_label = ttk.Label(self.receiver_editor, textvariable=self.receiver_error,
            style='Muted.TLabel', foreground='#DC2626', wraplength=1)
        def receiver_error_visibility(*args):
            if self.receiver_error.get():
                receiver_error_label.grid(row=1, column=0, columnspan=4, sticky='ew')
            else:
                receiver_error_label.grid_remove()
        self.receiver_error.trace_add('write', receiver_error_visibility)
        receiver_error_visibility()
        receiver_error_label.bind('<Configure>', lambda e: self._wrap_to_width(receiver_error_label, e.width))
        separator = ttk.Separator(server)
        separator.grid(row=2, column=0, sticky='ew', pady=12)
        source = ttk.Frame(server, style='Card.TFrame', borderwidth=0)
        source.grid(row=3, column=0, sticky='ew')
        source.columnconfigure(1, weight=1)
        ttk.Label(source, text='SavedVariables file', image=self.icons['folder'], compound='left',
                  style='Panel.TLabel').grid(row=0, column=0, padx=(0, 12))
        self.source_entry = ttk.Entry(source, textvariable=self.saved_file, state='readonly', width=1)
        self.source_entry.grid(row=0, column=1, sticky='ew', padx=(0, 10))
        placeholder = ttk.Label(self.source_entry, text='Select your GuildLevelTracker.lua file…',
                                style='Muted.TLabel')
        def source_placeholder(*args):
            if self.saved_file.get():
                placeholder.place_forget()
            else:
                placeholder.place(x=8, rely=.5, anchor='w', relwidth=.94)
        self.saved_file.trace_add('write', source_placeholder)
        source_placeholder()
        placeholder.bind('<Button-1>', lambda event: self.choose_file())
        choose = ttk.Button(source, text='Browse…', command=self.choose_file)
        choose.grid(row=0, column=2)
        self.buttons.append(choose)
        self.source_help = ttk.Label(server, style='Muted.TLabel', text=(
            'Usually found in: World of Warcraft → _classic_era_ (or your game folder) → WTF → Account → '
            '<YourAccount> → SavedVariables → GuildLevelTracker.lua\n'
            'The folder name depends on the WoW client and installation. WoW writes this file on logout or exit.'), wraplength=1)
        self.source_help.grid(row=4, column=0, sticky='ew', pady=(8, 0))
        self.source_help.bind('<Configure>', lambda e: self._wrap_to_width(self.source_help, e.width))
        card = ttk.Frame(outer, style='Card.TFrame', padding=12)
        card.grid(row=2, column=0, sticky='nsew')
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)
        characters_title = ttk.Label(card, text='Characters', image=self.icons['users'], compound='left', style='Panel.TLabel',
                  font=('Segoe UI', 13, 'bold'))
        characters_title.grid(row=0, column=0, sticky='w', pady=(0, 12))
        columns = ('name', 'realm', 'class', 'level', 'enrolled', 'public')
        # Reserve two complete rows even while the receiver editor is expanded.
        self.table = ttk.Treeview(card, columns=columns, show='headings', selectmode='browse', height=2)
        self.class_images = {name: class_icon(self.root, name, round(32 * scale)) for name in CLASSES}
        self.class_images['UNKNOWN'] = class_icon(self.root, '', round(32 * scale))
        minimums = dict(name=140, realm=110, **{'class': 180}, level=70, enrolled=110, public=190)
        for col, heading, width in (
            ('name', 'Character', 220), ('realm', 'Realm', 180), ('class', 'Class', 180),
            ('level', 'Level', 90), ('enrolled', 'Enrolled', 140), ('public', 'Guild overview', 210)):
            self.table.heading(col, text=heading)
            self.table.column(col, width=round(width * scale), minwidth=round(minimums[col] * scale),
                              anchor='w' if col in ('name', 'realm', 'class') else 'center')
        scrollbar = ttk.Scrollbar(card, orient='vertical', command=self.table.yview)
        scrollbar.grid(row=1, column=1, sticky='ns')
        horizontal = ttk.Scrollbar(card, orient='horizontal', command=self.table.xview)
        def horizontal_extent(first, last):
            horizontal.set(first, last)
            if float(first) <= 0 and float(last) >= 1:
                horizontal.grid_remove()
            else:
                horizontal.grid(row=2, column=0, sticky='ew')
            self.cells.schedule()
        def vertical_extent(first, last):
            scrollbar.set(first, last)
            self.cells.schedule()
        self.table.configure(yscrollcommand=vertical_extent, xscrollcommand=horizontal_extent)
        self.table.grid(row=1, column=0, sticky='nsew')
        self.cells = TableCells(self)
        self.empty_label = ttk.Label(self.table, text='Choose your GuildLevelTracker.lua file to load characters',
                                    style='Muted.TLabel', anchor='center', wraplength=400)
        self.empty_label.place(relx=.5, rely=.55, anchor='center')
        footer = ttk.Frame(shell, padding=(20, 0, 20, 14))
        footer.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        footer.bind('<Configure>', schedule_resize)
        card.bind('<Configure>', schedule_resize)
        footer.columnconfigure(0, weight=1)
        actions = ttk.Frame(footer)
        actions.grid(row=0, column=0, sticky='ew')
        self.action_buttons = []
        for index, (text, icon, command) in enumerate((
            ('Enroll selected', 'enroll', self.enroll), ('Sync enrolled', 'sync', self.sync),
            ('Show / hide in guild overview', 'eye', self.toggle_public),
            ('Rotate token', 'rotate', self.rotate), ('Revoke token', 'revoke', self.revoke), ('Log out', 'logout', self.logout))):
            button = ttk.Button(actions, text=text, image=self.icons[icon], compound='left', command=command,
                                style='Primary.TButton' if index == 0 else 'Danger.TButton' if index == 4 else 'TButton')
            self.action_buttons.append(button)
            self.buttons.append(button)
        actions.bind('<Configure>', lambda e: self._flow_buttons(actions, self.action_buttons, e.width, 6))
        self._flow_buttons(actions, self.action_buttons, 1000, 6)
        self.auto_check = ttk.Checkbutton(footer, text='Automatically sync when SavedVariables changes', variable=self.auto_sync, command=self.save_automatic)
        self.auto_check.grid(row=1, column=0, sticky='w', pady=(8, 0))
        options = ttk.Frame(footer)
        options.grid(row=3, column=0, sticky='w')
        ttk.Checkbutton(options, text='Start at Windows sign-in', variable=self.startup_enabled,
                        command=self.toggle_startup).pack(side='left')
        ttk.Button(options, text='WoW installation', command=self.choose_installation).pack(side='left', padx=8)
        ttk.Button(options, text='About', command=lambda: messagebox.showinfo(PRODUCT_NAME, f'{PRODUCT_NAME} {VERSION}\nDevelopment candidate; compatibility verification pending.', parent=self.root)).pack(side='left')
        ttk.Button(options, text='Use existing credential folder', command=self.choose_profile).pack(side='left', padx=8)
        self.status_label = ttk.Label(footer, textvariable=self.status, image=self.icons['info'],
                                      compound='left', wraplength=1, foreground=muted)
        self.status_label.grid(row=2, column=0, sticky='ew', pady=(6, 0))
        self.status_label.bind('<Configure>', lambda e: self._wrap_to_width(self.status_label, e.width))

    def choose_installation(self):
        if self.busy:
            return
        try:
            remembered = self.preferences.wow_root()
            installations = discover_installations(remembered=remembered)
        except (OSError, ValueError) as error:
            self.status.set(f'Cannot detect WoW: {error}')
            return
        dialog = tk.Toplevel(self.root)
        dialog.title('Choose World of Warcraft installation')
        dialog.transient(self.root)
        dialog.columnconfigure(0, weight=1)
        chosen = preselected(installations, remembered)
        value = tk.StringVar(value=str(chosen.root) if chosen else '')
        ttk.Label(dialog, text='Choose your WoW client folder. Addon compatibility still requires in-game verification.',
                  wraplength=500).grid(row=0, column=0, padx=16, pady=12, sticky='w')
        ttk.Combobox(dialog, textvariable=value, values=[str(item.root) for item in installations], width=65,
                     state='readonly').grid(row=1, column=0, padx=16, sticky='ew')
        feedback = tk.StringVar(value='No installation found. Use Browse.' if not installations else
                                'Multiple installations found. Choose one.' if chosen is None else 'Installation found. Confirm to save.')
        ttk.Label(dialog, textvariable=feedback, wraplength=500).grid(row=2, column=0, padx=16, pady=8, sticky='w')
        actions = ttk.Frame(dialog)
        actions.grid(row=3, column=0, padx=16, pady=12, sticky='e')
        def browse():
            folder = filedialog.askdirectory(parent=dialog, title='Choose folder containing WoW executable')
            if folder:
                value.set(folder)
        def save():
            try:
                item = self.preferences.select_installation(value.get())
            except (OSError, ValueError) as error:
                feedback.set(str(error))
                return
            self.status.set(f'WoW installation selected: {item.root}. No game files changed.')
            dialog.destroy()
        ttk.Button(actions, text='Browse', command=browse).pack(side='left', padx=4)
        ttk.Button(actions, text='Use this installation', command=save).pack(side='left', padx=4)
        ttk.Button(actions, text='Cancel', command=dialog.destroy).pack(side='left', padx=4)
        dialog.grab_set()

    def save_automatic(self):
        try:
            self.preferences.set_automatic(self.auto_sync.get())
        except (OSError, ValueError) as error:
            self.status.set(f'Cannot save automatic sync preference: {error}')

    def toggle_startup(self):
        try:
            if self.startup_enabled.get():
                self.startup.enable()
            else:
                self.startup.disable()
            self.status.set('Windows sign-in startup setting saved.')
        except (OSError, ValueError, RuntimeError) as error:
            self.status.set(f'Cannot change Windows startup: {error}')
        finally:
            self.startup_enabled.set(self.startup.enabled())

    def choose_profile(self):
        if self.busy:
            return
        folder = filedialog.askdirectory(title='Choose existing receiver credential folder')
        if not folder:
            return
        try:
            client = self.settings.select(self.api.get(), profile=folder)
        except (OSError, ValueError, RuntimeError, workflow.WorkflowError) as error:
            self.status.set(f'Cannot use existing profile: {error}')
            return
        self.client = client
        self.startup_error = None
        self.last_mtime = None
        self.synced_snapshot = None
        self.visibility.clear()
        self.status.set('Existing receiver-bound profile selected; credentials preserved.')
        self.refresh()

    def change_receiver(self):
        if self.busy:
            return
        self.receiver_expanded = not self.receiver_expanded
        if self.receiver_expanded:
            self.receiver_editor.grid(row=1, column=0, sticky='ew', pady=(12, 0))
            self.change_button.configure(text='Hide private receiver')
            self.receiver_entry.focus_set()
        else:
            self.receiver_editor.grid_remove()
            self.change_button.configure(text='Edit private receiver')
            self.change_button.focus_set()

    def copy_receiver(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.receiver_value.get())
        self.status.set('Receiver address copied.')

    def save_receiver(self):
        if self.busy:
            return
        try:
            client = self.settings.select(self.receiver_value.get())
        except (OSError, ValueError, RuntimeError, workflow.WorkflowError) as error:
            self.receiver_error.set(f'Cannot change receiver: {error}')
            return
        self.client = client
        self.api.set(client.base)
        self.receiver_value.set(client.base)
        self.receiver_error.set('')
        self.startup_error = None
        self.visibility.clear()
        self.last_mtime = None
        self.synced_snapshot = None
        self.status.set('Receiver selected. Sign in with Discord if needed.')
        self.refresh()

    def _base(self):
        if self.startup_error or self.client is None:
            raise workflow.WorkflowError(self.startup_error or 'Select a private receiver first')
        return self.client

    def _file_text(self):
        path = self.saved_file.get()
        wow_root = Path(os.environ.get('WOW_LEVEL_TRACKER_WOW_ROOT', str(DEFAULT_WOW_ROOT)))
        example = expected_savedvariables_example(wow_root)
        if not path:
            raise workflow.WorkflowError('Choose the WoW SavedVariables file first.')
        if not Path(path).is_file():
            raise workflow.WorkflowError('Saved file no longer exists. Use Browse to select GuildLevelTracker.lua. Example: ' + str(example))
        return read_file(Path(path))

    def choose_file(self):
        wow_root = Path(os.environ.get('WOW_LEVEL_TRACKER_WOW_ROOT', str(DEFAULT_WOW_ROOT)))
        account_root = wow_root / 'WTF' / 'Account'
        initial_dir = (
            account_root if account_root.is_dir() else
            wow_root if wow_root.is_dir() else Path.home()
        )
        path = filedialog.askopenfilename(title='Select GuildLevelTracker.lua',
            initialdir=str(initial_dir),
            filetypes=(('WoW SavedVariables', '*.lua'), ('All files', '*.*')))
        if path:
            try:
                workflow.characters_from_database(workflow.read_database(read_file(Path(path))))
                path = self.preferences.select_file(path)
            except (OSError, ValueError, RuntimeError, workflow.WorkflowError) as error:
                self.status.set(f'Cannot select SavedVariables file: {error}')
                return
            self.saved_file.set(path)
            self.last_mtime = None
            self.visibility.clear()
            self.refresh()
            self.update_visibility()

    def refresh(self):
        selection = self.table.selection()
        selected_key = None
        if selection and selection[0] in self.rows:
            char = self.rows[selection[0]]
            selected_key = (char['name'], char['realm'])
        for item in self.table.get_children():
            self.table.delete(item)
        self.rows.clear()
        try:
            text = self._file_text()
            records = workflow.characters_from_database(workflow.read_database(text))
        except (OSError, ValueError, RuntimeError, workflow.WorkflowError) as error:
            if self.saved_file.get():
                self.status.set(f'Cannot read SavedVariables: {error}')
            self.counts.set('—   CHARACTERS')
            self.empty_label.configure(text='SavedVariables unavailable. Browse to choose the file again.' if self.saved_file.get() else
                                       'Choose your GuildLevelTracker.lua file to load characters. Example: ' + str(expected_savedvariables_example()))
            self.empty_label.place(relx=.5, rely=.55, anchor='center')
            self.action_buttons[0].state(['disabled'])
            self.action_buttons[1].state(['disabled'])
            self._draw_visibility()
            return
        tokens = {}
        if self.client:
            try:
                data = self.client.vault(self.client.characters_path)
                tokens = data
                read_public(data.get('_public'))  # Validate legacy JSON; never use it as truth.
            except (ValueError, OSError, RuntimeError, workflow.WorkflowError) as error:
                self.status.set(f'Cannot read character profile: {error}')
        self.counts.set(f'{len(records)}   CHARACTERS')
        self.empty_label.place_forget()
        if not records:
            self.empty_label.configure(text='No characters found. Log out of WoW to update SavedVariables.')
            self.empty_label.place(relx=.5, rely=.55, anchor='center')
        if not self.busy:
            for button in self.action_buttons[:2]:
                button.state(['!disabled'] if records else ['disabled'])
        for index, char in enumerate(records):
            key = char['name'] + '|' + char['realm']
            class_key = str(char['class']).upper().replace(' ', '').replace('_', '')
            item = self.table.insert('', 'end', iid=str(index),
                image=self.class_images.get(class_key, self.class_images['UNKNOWN']),
                values=(
                char['name'], char['realm'], char['class'], char['level'],
                '✓ Yes' if key in tokens else '× No', self.visibility.get(key, 'Unavailable')))
            self.rows[item] = char
            if (char['name'], char['realm']) == selected_key:
                self.table.selection_set(item)
        self._draw_visibility()

    def _draw_visibility(self):
        self.cells.schedule()

    def selected(self):
        values = self.table.selection()
        if not values:
            raise workflow.WorkflowError('Select a character first.')
        return self.rows[values[0]]

    def run(self, label, operation, success=None):
        if self.busy:
            return
        self.busy = True
        for button in self.buttons:
            button.state(['disabled'])
        self.status.set(label)
        def work():
            try:
                result = operation()
                self.events.put((True, result, success))
            except (workflow.WorkflowError, OSError, ValueError, RuntimeError) as error:
                self.events.put((False, str(error), None))
        threading.Thread(target=work, daemon=True).start()

    def login(self):
        try: client = self._base()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
        self.run('Waiting for Discord browser sign-in…', lambda: client.login(),
                 lambda uid: f'Signed in to Discord account {uid}.')

    def enroll(self):
        try:
            char = self.selected()
            text = self._file_text()
        except (workflow.WorkflowError, OSError, ValueError) as error:
            self.status.set(str(error)); return
        try: client = self._base()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
        self.run('Enrolling selected character…',
                 lambda: client.enroll(text, char['name'], char['realm']),
                 lambda _: f"Enrolled {char['name']} @ {char['realm']} and saved its token securely.")

    def sync(self, automatic=False):
        if self.busy:
            return
        text = getattr(self, "pending_snapshot", None) if automatic else None
        try: text = text if text is not None else self._file_text()
        except (workflow.WorkflowError, OSError, ValueError) as error:
            self.status.set(str(error)); return
        try: client = self._base()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
        def finish(result):
            self.refresh()
            if automatic and result['failed']:
                return f"Automatic sync: {result['sent']} sent, {result['failed']} failed. Retrying automatically; after three attempts, waiting five minutes."
            elif automatic:
                self.synced_snapshot = text
                self.retry_count = 0
            return f"Sync complete: {result['sent']} sent, {result['skipped']} skipped, {result['failed']} failed."
        self.syncing = True
        self.run('Syncing enrolled characters…', lambda: client.sync(text, skip_unchanged=automatic), finish)

    def toggle_public(self):
        try:
            char = self.selected()
            client = self._base()
        except (workflow.WorkflowError, OSError, ValueError, RuntimeError) as error:
            self.status.set(str(error))
            return
        def operation():
            visible = not client.visibility_status(char['name'], char['realm'])
            client.visibility(char['name'], char['realm'], visible)
            return visible
        self.run('Updating guild overview privacy…', operation,
                 lambda state: 'Character is now visible in the guild overview.' if state
                 else 'Character is hidden from the guild overview.')

    def _server_visibility(self, client, records):
        states, errors = {}, []
        public = set()
        for char in records:
            key = char['name'] + '|' + char['realm']
            try:
                visible = client.visibility_status(char['name'], char['realm'])
                states[key] = 'Shown' if visible else 'Hidden'
                if visible:
                    public.add(key)
            except (workflow.WorkflowError, OSError, ValueError, RuntimeError) as error:
                states[key] = 'Unavailable'
                errors.append(str(error))
        # Persist cache only when the complete server read succeeded.
        if not errors and records:
            try:
                vault = client.vault(client.characters_path)
                vault['_public'] = write_public(public)
                client.persist(client.characters_path, vault)
            except (workflow.WorkflowError, OSError, ValueError, RuntimeError):
                # The optional local cache cannot invalidate server status.
                pass
        return states, errors

    def rotate(self): self._credential(False)
    def revoke(self): self._credential(True)
    def _credential(self, revoke):
        try: char = self.selected()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
        try: client = self._base()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
        if revoke and not messagebox.askyesno('Revoke token',
                f"Revoke the token for {char['name']} on {char['realm']}?", parent=self.root):
            return
        label = 'Revoking character token…' if revoke else 'Rotating character token…'
        self.run(label, lambda: client.credential(char['name'], char['realm'], revoke),
                 lambda _: 'Character token revoked.' if revoke else 'Character token rotated.')

    def logout(self):
        try: client = self._base()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
        self.run('Logging out…', lambda: client.logout(), lambda _: 'Logged out. Character tokens remain until revoked.')

    def _poll(self):
        try:
            while True:
                ok, value, success = self.events.get_nowait()
                self.busy = False
                for button in self.buttons:
                    button.state(['!disabled'])
                try:
                    self.status.set(success(value) if ok and success else str(value))
                except (workflow.WorkflowError, OSError, ValueError, RuntimeError) as error:
                    self.status.set(str(error))
                reading = getattr(self, 'visibility_read', False)
                self.visibility_read = False
                syncing = getattr(self, 'syncing', False)
                self.syncing = False
                if not reading and not syncing:
                    self.visibility.clear()
                self.refresh()
                if not reading and not syncing:
                    self.update_visibility()
        except queue.Empty:
            pass
        self._schedule(100, self._poll)

    def update_visibility(self):
        if not self.client or not self.rows or self.busy:
            return
        client = self.client
        records = list(self.rows.values())
        def finish(result):
            states, errors = result
            self.visibility = states
            self.refresh()
            if errors:
                return 'Guild overview unavailable: ' + errors[0]
            return 'Guild overview status refreshed from receiver.'
        # A separate completion marker avoids recursively scheduling reads.
        self.run('Reading guild overview status…', lambda: self._server_visibility(client, records), finish)
        self.visibility_read = True

    def _watch_file(self):
        if self.auto_sync.get() and self.saved_file.get() and not self.rows and not self.busy:
            self.refresh()
        if self.auto_sync.get() and self.saved_file.get() and self.rows and self.client and not self.busy:
            try:
                # Character sync uses its own DPAPI-protected credential.
                # An expired Discord session must not stop automatic sync.
                tokens = self.client.vault(self.client.characters_path)
                if not any(c['name'] + '|' + c['realm'] in tokens for c in self.rows.values()):
                    raise workflow.WorkflowError('Enroll a character before automatic sync.')
                text = self._file_text()
                workflow.characters_from_database(workflow.read_database(text))
                stamp = hashlib.sha256(text.encode('utf-8')).hexdigest()
                if stamp != self.last_mtime:
                    self.last_mtime = stamp
                    self.retry_count = 0
                    self.retry_at = 0
                now = time.monotonic()
                if getattr(self, 'retry_count', 0) >= 3 and now >= self.retry_at:
                    self.retry_count = 0
                if (getattr(self, 'synced_snapshot', None) != text and
                        getattr(self, 'retry_count', 0) < 3 and
                        now >= getattr(self, 'retry_at', 0)):
                    self.pending_snapshot = text
                    self.retry_count = getattr(self, 'retry_count', 0) + 1
                    delays = getattr(self, 'RETRY_INTERVALS', (10, 30, 300))
                    self.retry_at = now + delays[self.retry_count - 1]
                    self.sync(automatic=True)
            except (OSError, ValueError, RuntimeError, workflow.WorkflowError) as error:
                self.status.set(f'Automatic sync unavailable: {error}')
        self._schedule(5000, self._watch_file)


def main():
    import sys
    if sys.argv[1:] == ['--uninstall-options']:
        from uninstall_options import main as uninstall_options
        raise SystemExit(uninstall_options())
    if sys.argv[1:] == ['--version']:
        workflow.announce(VERSION)
        return
    onboarding = sys.argv[1:] == ['--onboard']
    background = sys.argv[1:] == ['--background']
    if sys.argv[1:] == ['--check-ui']:
        from immersive_client import ImmersiveWindow  # Verify frozen frontend imports without loading a real profile.
        root = tk.Tk()
        root.withdraw()
        root.update()
        root.destroy()
        return
    if sys.argv[1:] and not onboarding and not background:
        workflow.main()
        return
    instance = SingleInstance()
    if not instance.acquire():
        if not background:
            from native_tray import request_open
            request_open()
        return
    try:
        root = tk.Tk()
        from immersive_client import ImmersiveWindow
        try:
            window = ImmersiveWindow(root)
        except (OSError, ValueError, RuntimeError):
            messagebox.showerror(PRODUCT_NAME, 'The isolated product profile or Windows integration '
                                 'could not be opened safely. Existing data was preserved.', parent=root)
            root.destroy()
            return
        if onboarding:
            window._schedule(250, window.setup_wizard)
        elif background and window.tray is not None:
            root.withdraw()
        root.mainloop()
    finally:
        instance.close()


if __name__ == '__main__':
    main()
