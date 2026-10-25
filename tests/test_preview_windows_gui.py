"""Synthetic preview contracts; native rendering requires a Windows Tk desktop."""
import socket
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
try:
    import tkinter
    HAS_TK = True
except ModuleNotFoundError:
    HAS_TK = False
    with patch.dict(sys.modules, {'tkinter': Mock(), 'tkinter.ttk': Mock(),
                                 'tkinter.filedialog': Mock(), 'tkinter.messagebox': Mock()}):
        import preview_windows_gui as p
else:
    import preview_windows_gui as p


class PreviewTests(unittest.TestCase):
    def test_fixture_and_real_parser(self):
        data = p.load_data()
        records = p.gui.workflow.characters_from_database(
            p.gui.workflow.read_database(p.synthetic_lua(data)))
        self.assertEqual(records, [
            dict(name='Character1', realm='TestRealm', **{'class': 'DRUID'}, level=13),
            dict(name='Character2', realm='TestRealm', **{'class': 'WARRIOR'}, level=25)])
        self.assertEqual([c['visibility'] for c in data['characters']], ['Shown', 'Unavailable'])
        self.assertEqual(set(p.MemoryEnrollment(data).vault(None)), {'Character1|TestRealm'})
        self.assertEqual(p.MemoryEnrollment(data, True).vault(None), {})
        self.assertIsNone(data['account']['member_count'])

    def test_reuses_production_layout_and_renderer(self):
        self.assertIs(p.PreviewWindow._layout, p.gui.TrackerWindow._layout)
        self.assertIs(p.PreviewWindow.refresh, p.gui.TrackerWindow.refresh)
        self.assertIs(p.PreviewWindow._draw_visibility, p.gui.TrackerWindow._draw_visibility)

    def test_network_and_production_boundaries_blocked_and_restored(self):
        original = socket.create_connection
        with p.offline_guard():
            for operation in (lambda: socket.create_connection(('127.0.0.1', 1)),
                              lambda: socket.getaddrinfo('example.invalid', 443),
                              lambda: p.gui.workflow.Client('https://example.invalid', Path('/unused')),
                              lambda: p.gui.ReceiverSettings(Path('/unused')),
                              lambda: p.gui.GuiPreferences(Path('/unused')),
                              lambda: p.gui.read_file('/unused'),
                              lambda: p.gui.workflow.load_vault('/unused'),
                              lambda: p.gui.workflow.save_vault('/unused', {})):
                with self.assertRaisesRegex(RuntimeError, 'blocked'):
                    operation()
            with self.assertRaisesRegex(RuntimeError, 'blocked'):
                socket.socket.connect(None, ('127.0.0.1', 1))
        self.assertIs(socket.create_connection, original)

    def test_empty_missing_and_memory_file(self):
        window = p.PreviewWindow.__new__(p.PreviewWindow)
        window.data = p.load_data()
        window.saved_file = Mock()
        window.saved_file.get.return_value = ''
        with self.assertRaisesRegex(p.gui.workflow.WorkflowError, 'Choose'):
            window._file_text()
        window.saved_file.get.return_value = window.data['savedvariables']['preview_selected_path']
        window.preview_state = 'missing-file'
        with self.assertRaisesRegex(p.gui.workflow.WorkflowError, 'no longer exists'):
            window._file_text()
        window.preview_state = 'filled'
        with p.offline_guard():
            self.assertEqual(len(p.gui.workflow.characters_from_database(
                p.gui.workflow.read_database(window._file_text()))), 2)

    def test_actions_cannot_run_operations(self):
        window = p.PreviewWindow.__new__(p.PreviewWindow)
        window.data = p.load_data()
        window.status = Mock()
        operation = Mock()
        window.run('synthetic', operation)
        operation.assert_not_called()
        with self.assertRaises(p.gui.workflow.WorkflowError):
            window._base()

    @unittest.skipUnless(HAS_TK and sys.platform == 'win32', 'Windows Tk desktop required')
    def test_receiver_expansion_gives_space_back_on_collapse(self):
        for size in ('1100x720', '1403x925'):
            with self.subTest(size=size), p.offline_guard():
                root = p.gui.tk.Tk()
                try:
                    root.tk.call('tk', 'scaling', 96 / 72)
                    window = p.PreviewWindow(root, p.load_data())
                    root.geometry(size)
                    root.update()
                    collapsed_height = window.table.winfo_height()
                    footer_y = window.auto_check.winfo_rooty()
                    for index in range(2, 50):
                        window.table.insert('', 'end', iid=str(index), values=('Synthetic',) * 6)
                    root.update()
                    self.assertEqual(window.table.winfo_height(), collapsed_height)
                    self.assertLess(window.table.yview()[1], 1)
                    self.assertEqual(window.viewport.yview(), (0.0, 1.0))
                    for _ in range(2):
                        window.change_receiver()
                        root.update()
                        self.assertLess(window.table.winfo_height(), collapsed_height)
                        self.assertEqual(window.viewport.yview(), (0.0, 1.0))
                        card = window.table.master
                        connection = window.receiver_editor.master
                        gap = card.winfo_y() - (connection.winfo_y() + connection.winfo_height())
                        self.assertGreaterEqual(gap, 12)
                        self.assertLessEqual(gap, 16)
                        self.assertEqual(card.master.grid_rowconfigure(2)['weight'], 1)
                        self.assertFalse(window.viewport.master.grid_slaves(row=0, column=1))
                        self.assertLessEqual(window.status_label.winfo_rooty() +
                                             window.status_label.winfo_height(),
                                             root.winfo_rooty() + root.winfo_height())
                        self.assertEqual(window.auto_check.winfo_rooty(), footer_y)
                        second_row = window.table.bbox('1')
                        self.assertTrue(second_row)
                        self.assertLessEqual(second_row[1] + second_row[3], window.table.winfo_height())
                        window.change_receiver()
                        root.update()
                        self.assertEqual(window.table.winfo_height(), collapsed_height)
                finally:
                    root.destroy()

    @unittest.skipUnless(HAS_TK and sys.platform == 'win32', 'Windows Tk desktop required')
    def test_native_states_sizes_and_dpi(self):
        for dpi in (100, 125, 150):
            for size in ((1403, 925), (1100, 720), (900, 650), (800, 600)):
                for state in p.STATES:
                    with self.subTest(dpi=dpi, size=size, state=state), p.offline_guard():
                        root = p.gui.tk.Tk()
                        try:
                            root.tk.call('tk', 'scaling', 96 / 72 * dpi / 100)
                            window = p.PreviewWindow(root, p.load_data(), state)
                            root.geometry(f'{size[0]}x{size[1]}')
                            window.status.set('Synthetic status: ' + 'A long but non-secret message. ' * 6)
                            root.update()
                            self.assertEqual(len(window.rows), 0 if state in (
                                'first-launch', 'missing-file') else 2)
                            if window.rows:
                                values = window.table.item('1', 'values')
                                self.assertEqual(values[-1], 'Unavailable')
                                self.assertTrue(window.table.item('0', 'image'))
                            self.assertEqual(window.receiver_expanded, state == 'receiver-expanded')
                            self.assertTrue(window.login_button.winfo_ismapped())
                            for widget in window.action_buttons + [window.status_label, window.auto_check]:
                                x = widget.winfo_rootx() - root.winfo_rootx()
                                y = widget.winfo_rooty() - root.winfo_rooty()
                                self.assertGreaterEqual(x, 0)
                                self.assertGreaterEqual(y, 0)
                                self.assertLessEqual(x + widget.winfo_width(), size[0])
                                self.assertLessEqual(y + widget.winfo_height(), size[1])
                            row_height = int(p.gui.ttk.Style(root).lookup('Treeview', 'rowheight'))
                            heading_height = window.table.winfo_reqheight() - row_height
                            self.assertGreaterEqual(window.table.winfo_height(), heading_height + row_height)
                            # One upper grid avoids independently reserved panel heights.
                            self.assertIs(window.table.master.master.master, window.viewport)
                            if size in ((1100, 720), (1403, 925)) and dpi == 100:
                                self.assertEqual(window.viewport.yview(), (0.0, 1.0))
                            if window.rows and dpi == 100 and size in ((1100, 720), (1403, 925)):
                                # A clipped row remains reachable through Treeview's
                                # own vertical scroll; verify that it can be brought fully into view.
                                window.table.see('1')
                                root.update_idletasks()
                                box = window.table.bbox('1')
                                self.assertTrue(box)
                                self.assertLessEqual(box[1] + box[3], window.table.winfo_height())
                            self.assertLessEqual(window.viewport.winfo_width(), size[0])
                            self.assertGreater(window.source_help.winfo_reqheight(), 0)
                            for button in window.action_buttons:
                                self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth())
                        finally:
                            root.destroy()
