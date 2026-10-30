"""Display preparation model only; no actual display API on a developer machine."""
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import windows_test_desktop as d


class DesktopTests(unittest.TestCase):
    def backend(self, modes=((1920, 1080),)):
        class Backend:
            def __init__(self): self.size, self.changes = (1024, 768), []
            def screen(self): return self.size
            def current(self): return SimpleNamespace(dmPelsWidth=self.size[0], dmPelsHeight=self.size[1], dmBitsPerPel=32)
            def modes(self):
                return [SimpleNamespace(dmPelsWidth=w, dmPelsHeight=h, dmBitsPerPel=32) for w,h in modes]
            def apply(self, mode, test=False):
                if not test:
                    self.size = d.dimensions(mode)
                    self.changes.append(self.size)
                return True
        return Backend()

    def test_change_is_temporary_even_when_test_run_raises(self):
        backend = self.backend()
        with self.assertRaisesRegex(ValueError, 'synthetic'):
            with d.test_desktop(backend):
                self.assertEqual(backend.size, (1920, 1080))
                raise ValueError('synthetic test failure')
        self.assertEqual(backend.size, (1024, 768))
        self.assertEqual(backend.changes, [(1920, 1080), (1024, 768)])

    def test_unsupported_display_is_blocked_without_changing_mode(self):
        backend = self.backend(modes=((800, 600),))
        with self.assertRaisesRegex(RuntimeError, 'BLOCKED'):
            with d.test_desktop(backend): self.fail('Unsupported desktop must not run tests')
        self.assertEqual(backend.changes, [])

    def test_regular_or_self_hosted_machine_is_not_authorized(self):
        self.assertFalse(d.hosted_runner({}))
        self.assertFalse(d.hosted_runner({'GITHUB_ACTIONS': 'true', 'RUNNER_OS': 'Windows', 'RUNNER_ENVIRONMENT': 'self-hosted'}))
        self.assertTrue(d.hosted_runner({'GITHUB_ACTIONS': 'true', 'RUNNER_OS': 'Windows', 'RUNNER_ENVIRONMENT': 'github-hosted'}))
