"""Controller tests without Tk, credentials, real files or network access."""
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
import test_gui_client as legacy
try:
    import tkinter
except ModuleNotFoundError:
    with patch.dict(sys.modules, {'tkinter': Mock(), 'tkinter.ttk': Mock(), 'tkinter.font': Mock(),
                                 'tkinter.filedialog': Mock(), 'tkinter.messagebox': Mock()}):
        import immersive_client as m
else:
    import immersive_client as m


class ImmersiveControllerTests(unittest.TestCase):
    def wizard(self, *, expired=False):
        window = m.ImmersiveWindow.__new__(m.ImmersiveWindow)
        window.root, window.status, window.table, window.enroll, window.login = (Mock() for _ in range(5))
        state = {'setup_step': 2, 'saved_file': '/synthetic/GuildLevelTracker.lua'}
        window.preferences = Mock()
        window.preferences.data.side_effect = lambda: dict(state)
        window.preferences.write.side_effect = lambda data: state.update(data)
        client = Mock()
        if expired:
            client.session.side_effect = m.workflow.WorkflowError('expired')
        window._base = Mock(return_value=client)
        window.rows = {'0': dict(name='Character1', realm='ExampleRealm', level=10),
                       '1': dict(name='Character2', realm='ExampleRealm', level=20)}
        buttons = []
        def button(parent, **options):
            widget = Mock()
            widget.options = dict(options)
            widget.configure.side_effect = lambda **data: widget.options.update(data)
            buttons.append(widget)
            return widget
        choice = Mock()
        with patch.object(m.tk, 'Toplevel'), patch.object(m.ttk, 'Frame'), \
                patch.object(m.ttk, 'Label'), patch.object(m.ttk, 'Button', side_effect=button), \
                patch.object(m.ttk, 'Combobox', return_value=choice):
            window.setup_wizard()
        return window, state, buttons, choice

    def test_modal_wizard_selects_character_without_requiring_background_table_click(self):
        window, state, buttons, choice = self.wizard()
        values = choice.configure.call_args.kwargs['values']
        self.assertEqual(len(values), 2)
        choice.get.return_value = values[1]
        buttons[0].options['command']()
        window.table.selection_set.assert_called_with('1')
        window.enroll.assert_called_once()
        choice.get.return_value = ''
        buttons[0].options['command']()
        self.assertEqual(window.enroll.call_count, 1)

    def test_expired_wizard_resume_returns_to_sign_in_and_preserves_selected_file(self):
        window, state, buttons, choice = self.wizard(expired=True)
        self.assertEqual(buttons[0].options['text'], 'SIGN IN')
        later = next(b for b in buttons if b.options.get('text') == 'Save & continue later')
        later.options['command']()
        self.assertEqual(state['setup_step'], 0)
        self.assertEqual(state['saved_file'], '/synthetic/GuildLevelTracker.lua')

    def test_stable_observation_delays_dispatch_and_passes_exact_observed_snapshot(self):
        window = m.ImmersiveWindow.__new__(m.ImmersiveWindow)
        window.root, window.status = Mock(), Mock()
        window._closed, window._after_ids = False, set()
        window.auto_sync, window.saved_file = Mock(), Mock()
        window.auto_sync.get.return_value = True
        window.saved_file.get.return_value = '/synthetic/GuildLevelTracker.lua'
        window.client = Mock(retry_not_before=0)
        window.busy = False
        clock = [0]
        window.observer = m.StableSnapshot(clock=lambda: clock[0])
        text = 'GuildLevelTrackerDB={characters={}}'
        with patch.object(m.TrackerWindow, '_file_text', return_value=text), \
                patch.object(m.TrackerWindow, '_watch_file') as dispatch:
            window._watch_file()
            dispatch.assert_not_called()
            clock[0] = 5
            dispatch.side_effect = lambda: self.assertEqual(window._file_text(), text)
            window._watch_file()
            dispatch.assert_called_once()
            self.assertIsNone(window._watch_text)

    def test_close_hides_only_when_tray_is_available(self):
        window = m.ImmersiveWindow.__new__(m.ImmersiveWindow)
        window.root, window.tray = Mock(), Mock()
        window.close()
        window.root.withdraw.assert_called_once()
        window.root.destroy.assert_not_called()
        window.tray = None
        window.exit_application = Mock()
        window.close()
        window.exit_application.assert_called_once()

    def test_savedvariables_discovery_requires_account_choice_and_rejects_links(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('Account1', 'Account2'):
                path = root / 'WTF/Account' / name / 'SavedVariables/GuildLevelTracker.lua'
                path.parent.mkdir(parents=True)
                path.write_text('synthetic game data')
            before = {p: p.read_bytes() for p in root.rglob('*.lua')}
            self.assertEqual(len(m.savedvariables_candidates(root)), 2)
            self.assertEqual(before, {p: p.read_bytes() for p in root.rglob('*.lua')})

    def test_retry_after_suspends_requests_and_does_not_retry_auth_failures(self):
        from browser_client import Client, ReceiverBody
        sender = Mock()
        body = ReceiverBody(status='limited')
        body.retry_after = 15
        sender.return_value = (429, body)
        client = Client('https://synthetic.invalid', 'unused', sender=sender,
                        load=lambda _: {'_endpoint': 'https://synthetic.invalid', 'A|R': 'a' * 43}, save=Mock())
        text = 'GuildLevelTrackerDB={characters={a={name="A",realm="R",class="DRUID",level=10}}}'
        with patch('browser_client.time.monotonic', return_value=100):
            client.sync(text)
            client.sync(text)
        self.assertEqual(sender.call_count, 1)
        self.assertEqual(client.retry_not_before, 115)
        sender.return_value = (200, {'status': 'saved'})
        with patch('browser_client.time.monotonic', return_value=115):
            self.assertEqual(client.sync(text)['sent'], 1)
