"""Small native Windows UI for the isolated WoW Forever receiver client."""
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

import browser_client as workflow
from install_selection import resolve_from_environment
from savedvariables import read_file


class TrackerWindow:
    def __init__(self, root):
        self.root = root
        self.root.title('WoW Forever Level Tracker')
        self.root.geometry('780x540')
        self.root.minsize(680, 430)
        self.profile = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'WoWLevelTracker'
        self.api = tk.StringVar()
        self.saved_file = tk.StringVar()
        self.auto_sync = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value='Enter the private receiver address, then sign in.')
        self.busy = False
        self.events = queue.Queue()
        self.client = None
        self.rows = {}
        self.last_mtime = None
        self._layout()
        try:
            candidate = resolve_from_environment()
            if candidate and Path(candidate).is_file():
                self.saved_file.set(str(candidate))
        except (OSError, ValueError, RuntimeError):
            pass
        self.refresh()
        self.root.after(100, self._poll)
        self.root.after(5000, self._watch_file)

    def _layout(self):
        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill='both', expand=True)
        ttk.Label(outer, text='WoW Forever Level Tracker', font=('Segoe UI', 17, 'bold')).pack(anchor='w')
        ttk.Label(outer, text='Private character sync • up to five enrolled characters per Discord user',
                  foreground='#526078').pack(anchor='w', pady=(2, 12))
        server = ttk.LabelFrame(outer, text='Private receiver', padding=10)
        server.pack(fill='x')
        ttk.Label(server, text='HTTPS address').grid(row=0, column=0, sticky='w')
        ttk.Entry(server, textvariable=self.api).grid(row=0, column=1, sticky='ew', padx=8)
        ttk.Button(server, text='Sign in with Discord', command=self.login).grid(row=0, column=2)
        server.columnconfigure(1, weight=1)
        source = ttk.Frame(outer)
        source.pack(fill='x', pady=(12, 8))
        ttk.Label(source, text='SavedVariables file').pack(side='left')
        ttk.Entry(source, textvariable=self.saved_file, state='readonly').pack(side='left', fill='x', expand=True, padx=8)
        ttk.Button(source, text='Choose…', command=self.choose_file).pack(side='right')
        columns = ('name', 'realm', 'class', 'level', 'enrolled', 'public')
        self.table = ttk.Treeview(outer, columns=columns, show='headings', selectmode='browse', height=12)
        for col, title, width in (
            ('name', 'Character', 150), ('realm', 'Realm', 150), ('class', 'Class', 120),
            ('level', 'Level', 65), ('enrolled', 'Enrolled', 85), ('public', 'Guild overview', 115)):
            self.table.heading(col, text=title)
            self.table.column(col, width=width, anchor='w' if col in ('name', 'realm', 'class') else 'center')
        self.table.pack(fill='both', expand=True)
        actions = ttk.Frame(outer)
        actions.pack(fill='x', pady=(10, 6))
        self.buttons = []
        for title, command in (
            ('Enroll selected', self.enroll), ('Sync enrolled', self.sync),
            ('Show / hide in guild overview', self.toggle_public),
            ('Rotate token', self.rotate), ('Revoke token', self.revoke), ('Log out', self.logout)):
            button = ttk.Button(actions, text=title, command=command)
            button.pack(side='left', padx=(0, 6))
            self.buttons.append(button)
        ttk.Checkbutton(outer, text='Automatically sync when SavedVariables changes',
                        variable=self.auto_sync).pack(anchor='w')
        ttk.Label(outer, textvariable=self.status, wraplength=740, foreground='#26354d').pack(anchor='w', pady=(8, 0))

    def _base(self):
        value = self.api.get().strip()
        self.client = workflow.Client(value, self.profile)
        return self.client

    def _file_text(self):
        path = self.saved_file.get()
        if not path:
            raise workflow.WorkflowError('Choose the WoW SavedVariables file first.')
        return read_file(Path(path))

    def choose_file(self):
        path = filedialog.askopenfilename(title='Select GuildLevelTracker.lua',
            filetypes=(('WoW SavedVariables', '*.lua'), ('All files', '*.*')))
        if path:
            self.saved_file.set(path)
            self.last_mtime = None
            self.refresh()

    def refresh(self):
        for item in self.table.get_children():
            self.table.delete(item)
        self.rows.clear()
        try:
            text = self._file_text()
            records = workflow.characters_from_database(workflow.read_database(text))
        except (OSError, ValueError, RuntimeError, workflow.WorkflowError):
            return
        tokens, public = {}, set()
        if self.client:
            try:
                data = self.client.vault(self.client.characters_path)
                tokens = data
                public = set(data.get('_public', []))
            except (ValueError, OSError, RuntimeError, workflow.WorkflowError):
                pass
        for index, char in enumerate(records):
            key = char['name'] + '|' + char['realm']
            item = self.table.insert('', 'end', iid=str(index), values=(
                char['name'], char['realm'], char['class'], char['level'],
                'Yes' if key in tokens else 'No', 'Shown' if key in public else 'Hidden'))
            self.rows[item] = char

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
        try: text = self._file_text()
        except (workflow.WorkflowError, OSError, ValueError) as error:
            self.status.set(str(error)); return
        try: client = self._base()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
        def finish(result):
            self.refresh()
            return f"Sync complete: {result['sent']} sent, {result['skipped']} not enrolled, {result['failed']} failed."
        self.run('Syncing enrolled characters…', lambda: client.sync(text), finish)

    def toggle_public(self):
        try:
            char = self.selected()
            client = self._base()
            key = char['name'] + '|' + char['realm']
            vault = client.vault(client.characters_path)
            visible = key not in set(vault.get('_public', []))
        except (workflow.WorkflowError, OSError, ValueError, RuntimeError) as error:
            self.status.set(str(error))
            return
        def operation():
            client.visibility(char['name'], char['realm'], visible)
            current = set(vault.get('_public', []))
            current.add(key) if visible else current.discard(key)
            vault['_public'] = sorted(current)
            client.persist(client.characters_path, vault)
            return visible
        self.run('Updating guild overview privacy…', operation,
                 lambda state: 'Character is now visible in the guild overview.' if state
                 else 'Character is hidden from the guild overview.')

    def rotate(self): self._credential(False)
    def revoke(self): self._credential(True)
    def _credential(self, revoke):
        try: char = self.selected()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
        try: client = self._base()
        except workflow.WorkflowError as error: self.status.set(str(error)); return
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
                for button in self.buttons: button.state(['!disabled'])
                self.status.set(success(value) if ok and success else str(value))
                if ok: self.refresh()
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _watch_file(self):
        if self.auto_sync.get() and self.saved_file.get() and not self.busy:
            try:
                stamp = Path(self.saved_file.get()).stat().st_mtime_ns
                if self.last_mtime is not None and stamp != self.last_mtime:
                    self.last_mtime = stamp
                    self.sync(automatic=True)
                elif self.last_mtime is None:
                    self.last_mtime = stamp
            except OSError as error:
                self.status.set(f'SavedVariables file unavailable: {error}')
        self.root.after(5000, self._watch_file)


def main():
    import sys
    if sys.argv[1:] == ['--check-ui']:
        root = tk.Tk()
        root.withdraw()
        root.update()
        root.destroy()
        return
    if sys.argv[1:]:
        workflow.main()
        return
    root = tk.Tk()
    TrackerWindow(root)
    root.mainloop()


if __name__ == '__main__':
    main()
