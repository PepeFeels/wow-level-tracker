"""GUI behavior with synthetic widgets and workflow boundaries."""
import json
import queue
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
try:
    import tkinter
except ModuleNotFoundError:
    # Controller-only tests; native layout test remains Windows-only.
    with patch.dict(sys.modules, {'tkinter': Mock(), 'tkinter.ttk': Mock(),
                                 'tkinter.filedialog': Mock(), 'tkinter.messagebox': Mock()}):
        import gui_client as g
else:
    import gui_client as g


class GuiTests(unittest.TestCase):
    def window(self):
        window = g.TrackerWindow.__new__(g.TrackerWindow)
        window.root = Mock()
        window._closed = False
        window._after_ids = set()
        window.status = Mock()
        window.busy = False
        window.buttons = [Mock(), Mock()]
        window.events = queue.Queue()
        window.visibility = {}
        return window

    def test_close_cancels_scheduled_callbacks_before_destroy(self):
        window = self.window()
        window._closed = False
        window._after_ids = {'after#1', 'after#2'}
        window.close()
        self.assertTrue(window._closed)
        self.assertEqual(window._after_ids, set())
        self.assertCountEqual(window.root.after_cancel.call_args_list,
                              [unittest.mock.call('after#1'), unittest.mock.call('after#2')])
        window.root.destroy.assert_called_once_with()

    def test_missing_saved_file_requests_explicit_selection(self):
        window = self.window()
        window.saved_file = Mock()
        window.saved_file.get.return_value = '/missing/GuildLevelTracker.lua'
        with self.assertRaisesRegex(g.workflow.WorkflowError, 'Use Browse') as caught:
            window._file_text()
        self.assertIn(str(g.expected_savedvariables_example()), str(caught.exception))

    def test_browse_starts_at_forever_account_directory_for_custom_root(self):
        window = self.window()
        window.saved_file, window.preferences = Mock(), Mock()
        window.preferences.select_file.return_value = '/new/GuildLevelTracker.lua'
        window.refresh, window.update_visibility = Mock(), Mock()
        window.visibility = {}
        root = r'D:\Games\World of Warcraft\_forever_'
        with patch.dict(g.os.environ, {'WOW_LEVEL_TRACKER_WOW_ROOT': root}), \
             patch.object(g.Path, 'is_dir', return_value=True), \
             patch.object(g.filedialog, 'askopenfilename', return_value='/new/GuildLevelTracker.lua') as dialog, \
             patch.object(g, 'read_file', return_value='GuildLevelTrackerDB={characters={}}'):
            window.choose_file()
        self.assertEqual(dialog.call_args.kwargs['initialdir'], str(g.Path(root) / 'WTF' / 'Account'))

    def test_choose_persists_before_switching_and_resets_visibility(self):
        window = self.window()
        window.saved_file = Mock()
        window.preferences = Mock()
        window.preferences.select_file.return_value = '/new/GuildLevelTracker.lua'
        window.refresh = Mock()
        window.update_visibility = Mock()
        window.visibility = {'Old|Realm': 'Shown'}
        with patch.object(g.filedialog, 'askopenfilename', return_value='/new/GuildLevelTracker.lua'), \
             patch.object(g, 'read_file', return_value='GuildLevelTrackerDB={characters={}}'):
            window.choose_file()
        window.preferences.select_file.assert_called_once_with('/new/GuildLevelTracker.lua')
        window.saved_file.set.assert_called_once_with('/new/GuildLevelTracker.lua')
        self.assertEqual(window.visibility, {})
        window.update_visibility.assert_called_once()

    def test_json_cache_contract(self):
        raw = g.write_public({'Å|R', 'A|R'})
        self.assertIsInstance(raw, str)
        self.assertEqual(json.loads(raw), ['A|R', 'Å|R'])
        self.assertEqual(g.read_public(raw), {'Å|R', 'A|R'})
        for bad in ('{}', '[1]', '["a","a"]', 'broken', []):
            with self.assertRaises(ValueError):
                g.read_public(bad)

    def test_status_failure_never_uses_cache_or_persists(self):
        for error in (OSError('offline'), g.workflow.WorkflowError('Session expired'),
                      g.workflow.WorkflowError('Invalid visibility status'),
                      ValueError('Invalid JSON'), RuntimeError('Read failed')):
            with self.subTest(error=error):
                window = self.window()
                window.visibility = {'A|R': 'Shown'}
                client = Mock()
                client.vault.return_value = {'_public': '["A|R"]'}
                client.visibility_status.side_effect = error
                window.client = client
                window.rows = {'0': {'name': 'A', 'realm': 'R'}}
                window.refresh = Mock()
                window.run = lambda label, operation, success: success(operation())
                window.update_visibility()
                self.assertEqual(window.visibility, {'A|R': 'Unavailable'})
                window.refresh.assert_called_once()
                client.vault.assert_not_called()
                client.persist.assert_not_called()

    def test_status_success_survives_cache_failure(self):
        for visible, expected in ((True, 'Shown'), (False, 'Hidden')):
            for failing_step in ('vault', 'persist'):
                for error in (OSError('disk error'), ValueError('Invalid vault'),
                              RuntimeError('DPAPI failed'),
                              g.workflow.WorkflowError('Profile unavailable')):
                    with self.subTest(visible=visible, step=failing_step, error=error):
                        window = self.window()
                        client = Mock()
                        client.visibility_status.return_value = visible
                        client.vault.return_value = {'_public': '["Old|R"]'}
                        getattr(client, failing_step).side_effect = error
                        window.client = client
                        window.rows = {'0': {'name': 'A', 'realm': 'R'}}
                        window.refresh = Mock()
                        results = []
                        def run(label, operation, success):
                            result = operation()
                            results.append(result)
                            success(result)
                        window.run = run
                        window.update_visibility()
                        self.assertEqual(results, [({'A|R': expected}, [])])
                        self.assertEqual(window.visibility, {'A|R': expected})
                        window.refresh.assert_called_once()

    def test_status_success_persists_json_string(self):
        window = self.window()
        client = Mock()
        client.visibility_status.return_value = True
        client.vault.return_value = {'_public': '["Old|R"]'}
        states, errors = window._server_visibility(client, [{'name': 'A', 'realm': 'R'}])
        self.assertEqual(states, {'A|R': 'Shown'})
        self.assertEqual(errors, [])
        self.assertEqual(client.persist.call_args.args[1]['_public'], '["A|R"]')

    def test_toggle_reads_server_before_mutation(self):
        window = self.window()
        window.selected = Mock(return_value={'name': 'A', 'realm': 'R'})
        client = Mock()
        client.visibility_status.return_value = True
        window._base = Mock(return_value=client)
        window.run = lambda label, operation, success: operation()
        window.toggle_public()
        client.visibility.assert_called_once_with('A', 'R', False)
        client.visibility_status.side_effect = g.workflow.WorkflowError('offline')
        client.visibility.reset_mock()
        with self.assertRaises(g.workflow.WorkflowError):
            window.toggle_public()
        client.visibility.assert_not_called()

    def test_worker_failure_queued_and_busy_prevents_second_job(self):
        window = self.window()
        operation = Mock(side_effect=g.workflow.WorkflowError('offline'))
        with patch.object(g.threading, 'Thread') as thread:
            window.run('working', operation)
            window.run('duplicate', operation)
            thread.assert_called_once()
            thread.call_args.kwargs['target']()
        self.assertEqual(window.events.get_nowait(), (False, 'offline', None))

    def test_receiver_dialog_blocked_while_busy(self):
        window = self.window()
        window.busy = True
        with patch.object(g.tk, 'Toplevel') as dialog:
            window.change_receiver()
        dialog.assert_not_called()

    def test_action_flow_uses_measured_button_sizes(self):
        for width, columns in ((1100, 3), (800, 2), (500, 1)):
            with self.subTest(width=width):
                frame = Mock()
                buttons = [Mock() for _ in range(6)]
                for button in buttons:
                    button.winfo_reqwidth.return_value = 270
                g.TrackerWindow._flow_buttons(frame, buttons, width, 3)
                for index, button in enumerate(buttons):
                    self.assertEqual(button.grid.call_args.kwargs['row'], index // columns)
                    self.assertEqual(button.grid.call_args.kwargs['column'], index % columns)
                self.assertEqual(frame.columnconfigure.call_args_list[2].kwargs['weight'],
                                 1 if columns == 3 else 0)

    def test_flow_keeps_three_columns_when_only_one_caption_is_long(self):
        frame = Mock()
        buttons = [Mock() for _ in range(6)]
        for button, width in zip(buttons, (140, 140, 300, 140, 140, 100)):
            button.winfo_reqwidth.return_value = width
        g.TrackerWindow._flow_buttons(frame, buttons, 650, 3)
        self.assertEqual(buttons[2].grid.call_args.kwargs['column'], 2)
        self.assertEqual(buttons[5].grid.call_args.kwargs['row'], 1)
        # Growing again must restore columns after a narrow layout.
        g.TrackerWindow._flow_buttons(frame, buttons, 400, 3)
        g.TrackerWindow._flow_buttons(frame, buttons, 650, 3)
        self.assertEqual(buttons[5].grid.call_args.kwargs['column'], 2)

    def test_help_and_status_wrap_to_actual_width(self):
        label = Mock()
        label.cget.return_value = 1000
        g.TrackerWindow._wrap_to_width(label, 617)
        label.configure.assert_called_once_with(wraplength=617)
        label.configure.reset_mock()
        label.cget.return_value = 617
        g.TrackerWindow._wrap_to_width(label, 617)
        label.configure.assert_not_called()

    def test_inline_receiver_toggle_preserves_configuration(self):
        window = self.window()
        window.receiver_expanded = False
        window.receiver_editor = Mock()
        window.change_button = Mock()
        window.receiver_entry = Mock()
        window.api = Mock()
        window.change_receiver()
        self.assertTrue(window.receiver_expanded)
        window.receiver_editor.grid.assert_called_once()
        window.change_button.configure.assert_called_with(text='Hide private receiver')
        window.change_receiver()
        self.assertFalse(window.receiver_expanded)
        window.receiver_editor.grid_remove.assert_called_once()
        window.api.set.assert_not_called()

    def test_copy_uses_displayed_edit_not_saved_address(self):
        window = self.window()
        window.root = Mock()
        window.receiver_value = Mock()
        window.receiver_value.get.return_value = 'https://edited.example.invalid'
        window.copy_receiver()
        window.root.clipboard_append.assert_called_once_with('https://edited.example.invalid')

    def test_receiver_save_uses_existing_security_boundary(self):
        window = self.window()
        window.settings = Mock()
        window.receiver_value = Mock()
        window.receiver_error = Mock()
        window.api = Mock()
        window.auto_sync = Mock()
        window.refresh = Mock()
        window.settings.select.side_effect = g.workflow.WorkflowError('HTTPS required')
        window.save_receiver()
        window.receiver_error.set.assert_called_once_with('Cannot change receiver: HTTPS required')
        window.refresh.assert_not_called()
        window.api.set.assert_not_called()
        window.settings.select.side_effect = None
        window.settings.select.return_value.base = g.DEFAULT_RECEIVER
        window.save_receiver()
        window.settings.select.assert_called_with(window.receiver_value.get())
        window.api.set.assert_called_once_with(g.DEFAULT_RECEIVER)
        self.assertIs(window.client, window.settings.select.return_value)

    def test_invalid_file_content_not_persisted(self):
        window = self.window()
        window.preferences, window.saved_file = Mock(), Mock()
        with patch.object(g.filedialog, 'askopenfilename', return_value='/new/GuildLevelTracker.lua'), \
             patch.object(g, 'read_file', return_value='os.execute("no")'):
            window.choose_file()
        window.preferences.select_file.assert_not_called()
        window.saved_file.set.assert_not_called()

    def test_revoke_requires_explicit_confirmation(self):
        window = self.window()
        window.root = Mock()
        window.selected = Mock(return_value={'name': 'A', 'realm': 'R'})
        window._base = Mock()
        window.run = Mock()
        with patch.object(g.messagebox, 'askyesno', return_value=False) as confirm:
            window.revoke()
        confirm.assert_called_once()
        window.run.assert_not_called()
        with patch.object(g.messagebox, 'askyesno', return_value=True):
            window.revoke()
        window.run.call_args.args[1]()
        window._base.return_value.credential.assert_called_once_with('A', 'R', True)

    def test_auto_sync_needs_file_rows_and_enrollment_not_discord_session(self):
        for file, rows, enrolled in (
                ('', {}, False),
                ('missing', {}, True),
                ('selected', {'0': {'name': 'A', 'realm': 'R'}}, False)):
            with self.subTest(file=file, rows=rows, enrolled=enrolled):
                window = self.window()
                window.root, window.client = Mock(), Mock()
                window.saved_file, window.auto_sync = Mock(), Mock()
                window.saved_file.get.return_value = file
                window.auto_sync.get.return_value = True
                window.rows = rows
                window.refresh = Mock()
                window.last_mtime = 1
                window._file_text, window.sync = Mock(), Mock()
                window.client.vault.return_value = {'A|R': 'synthetic'} if enrolled else {}
                with patch.object(g.Path, 'stat') as stat:
                    window._watch_file()
                stat.assert_not_called()
                window.sync.assert_not_called()
                window.client.session.assert_not_called()
                window.root.after.assert_called_once()

    def test_auto_sync_accepts_expired_discord_session_with_character_token(self):
        window = self.window()
        window.root, window.client = Mock(), Mock()
        window.startup_error = None
        window.saved_file, window.auto_sync = Mock(), Mock()
        window.saved_file.get.return_value = '/synthetic/GuildLevelTracker.lua'
        window.auto_sync.get.return_value = True
        window.rows = {'0': {'name': 'A', 'realm': 'R'}}
        window.last_mtime = 1
        window._file_text = Mock(return_value='GuildLevelTrackerDB={characters={}}')
        window.sync = Mock()
        window.client.session.side_effect = g.workflow.WorkflowError(
            'Login expired; sign in again'
        )
        window.client.vault.return_value = {'A|R': 'synthetic'}
        with patch.object(g.Path, 'stat') as stat, \
             patch.object(g.workflow, 'characters_from_database', return_value=[]):
            stat.return_value.st_mtime_ns = 2
            window._watch_file()
        window.client.session.assert_not_called()
        window.sync.assert_called_once_with(automatic=True)
        window.root.after.assert_called_once()

    def test_empty_refresh_disables_file_actions_without_demo_rows(self):
        window = self.window()
        window.table, window.cells = Mock(), Mock()
        window.table.selection.return_value = ()
        window.table.get_children.return_value = ()
        window.rows = {}
        window.saved_file = Mock()
        window.saved_file.get.return_value = ''
        window.counts, window.empty_label = Mock(), Mock()
        window.action_buttons = [Mock(), Mock()]
        window.refresh()
        self.assertEqual(window.rows, {})
        window.table.insert.assert_not_called()
        for button in window.action_buttons:
            button.state.assert_called_once_with(['disabled'])
        self.assertIn('Choose your GuildLevelTracker.lua', window.empty_label.configure.call_args.kwargs['text'])
        self.assertIn(str(g.expected_savedvariables_example()), window.empty_label.configure.call_args.kwargs['text'])

    def test_watcher_validates_content_before_change_detection(self):
        for content, expected in (('GuildLevelTrackerDB={characters={}}', True),
                                  ('os.execute("blocked")', False)):
            with self.subTest(content=content):
                window = self.window()
                window.root, window.client = Mock(), Mock()
                window.saved_file, window.auto_sync = Mock(), Mock()
                window.saved_file.get.return_value = '/synthetic/GuildLevelTracker.lua'
                window.auto_sync.get.return_value = True
                window.rows = {'0': {'name': 'A', 'realm': 'R'}}
                window.client.vault.return_value = {'A|R': 'synthetic'}
                window._file_text = Mock(return_value=content)
                window.sync = Mock()
                window.last_mtime = 1
                with patch.object(g.Path, 'stat') as stat:
                    stat.return_value.st_mtime_ns = 2
                    window._watch_file()
                self.assertEqual(window.sync.called, expected)
                stat.assert_not_called()
                if expected:
                    window.sync.assert_called_once_with(automatic=True)
                window.root.after.assert_called_once()

    @unittest.skipUnless(sys.platform == 'win32', 'Native Windows Tk required')
    def test_native_layout_components(self):
        root = g.tk.Tk()
        self.addCleanup(root.destroy)
        with patch('socket.socket', side_effect=AssertionError('Preview must be offline')), \
             patch.object(g.ReceiverSettings, 'current', return_value=g.DEFAULT_RECEIVER), \
             patch.object(g.ReceiverSettings, 'select', return_value=Mock()), \
             patch.object(g.Startup, 'enabled', return_value=False), \
             patch.object(g.GuiPreferences, 'automatic', return_value=False), \
             patch.object(g.GuiPreferences, 'saved_file', return_value=''), \
             patch.object(g.TrackerWindow, 'update_visibility'):
            window = g.TrackerWindow(root)
        root.deiconify()
        root.update()
        self.assertEqual(root.geometry().split('+')[0], '1100x720')
        self.assertEqual(window.api.get(), g.DEFAULT_RECEIVER)
        self.assertEqual(window.saved_file.get(), '')
        self.assertEqual(window.table.get_children(), ())
        self.assertEqual(len(window.table['columns']), 6)
        self.assertEqual(window.change_button['text'], 'Edit private receiver')
        self.assertFalse(window.receiver_editor.winfo_ismapped())
        self.assertTrue(window.login_button.winfo_ismapped())
        window.change_receiver()
        root.update_idletasks()
        self.assertTrue(window.receiver_editor.winfo_ismapped())
        self.assertTrue(window.login_button.winfo_ismapped())
        window.change_receiver()
        root.update_idletasks()
        self.assertFalse(window.receiver_editor.winfo_ismapped())

class AutoSyncRecoveryTests(unittest.TestCase):
    window = GuiTests.window
    # Reuse controller factory; only these tests exercise the watcher state machine.
    def test_bounded_retry_recovery_deduplication_and_busy(self):
        window = self.window()
        window.root, window.client = Mock(), Mock()
        window.startup_error = None
        window.saved_file, window.auto_sync = Mock(), Mock()
        window.saved_file.get.return_value = '/synthetic/GuildLevelTracker.lua'
        window.auto_sync.get.return_value = True
        window.rows = {'0': {'name': 'A', 'realm': 'R'}}
        window.client.vault.return_value = {'A|R': 'synthetic'}
        window.last_mtime = None
        content = 'GuildLevelTrackerDB={characters={}}'
        window._file_text = Mock(return_value=content)
        window.refresh = Mock()
        # Synchronous controller boundary; production run() serializes workers.
        window.run = lambda label, operation, success: success(operation())
        window.client.sync.return_value = {'sent': 0, 'skipped': 0, 'failed': 1}
        with patch.object(g.time, 'monotonic', return_value=1000):
            window._watch_file()
            window._watch_file()
        self.assertEqual(window.client.sync.call_count, 1)
        with patch.object(g.time, 'monotonic', return_value=1020):
            window._watch_file()
        with patch.object(g.time, 'monotonic', return_value=1060):
            window._watch_file()
        with patch.object(g.time, 'monotonic', return_value=1100):
            window._watch_file()
        self.assertEqual(window.client.sync.call_count, 3)
        # The unchanged snapshot recovers after a prolonged receiver outage.
        window.client.sync.return_value = {'sent': 1, 'skipped': 0, 'failed': 0}
        with patch.object(g.time, 'monotonic', return_value=1360):
            window._watch_file()
            window._watch_file()
        self.assertEqual(window.client.sync.call_count, 4)
        # A new snapshot starts a fresh bounded attempt cycle and can recover.
        window._file_text.return_value = content + '\n'
        window.client.sync.return_value = {'sent': 1, 'skipped': 0, 'failed': 0}
        window.busy = True
        window._watch_file()
        self.assertEqual(window.client.sync.call_count, 4)
        window.busy = False
        window._watch_file()
        window._watch_file()
        self.assertEqual(window.client.sync.call_count, 5)
        self.assertEqual(window.client.sync.call_args.args[0], content + '\n')
        # Incomplete file does not dispatch, then the completed file recovers.
        window._file_text.return_value = 'GuildLevelTrackerDB={'
        window._watch_file()
        self.assertEqual(window.client.sync.call_count, 5)
        window._file_text.return_value = content + '\n\n'
        window._watch_file()
        self.assertEqual(window.client.sync.call_count, 6)
        window.client.session.assert_not_called()


    def test_sync_completion_does_not_require_or_refresh_discord_session(self):
        window = self.window()
        window.root = Mock()
        window.syncing = True
        window.visibility = {'A|R': 'Shown'}
        window.refresh, window.update_visibility = Mock(), Mock()
        window.events.put((True, {'sent': 1}, lambda result: 'Sync complete'))
        window._poll()
        self.assertEqual(window.visibility, {'A|R': 'Shown'})
        window.update_visibility.assert_not_called()
        self.assertFalse(window.busy)
        window.status.set.assert_called_with('Sync complete')
