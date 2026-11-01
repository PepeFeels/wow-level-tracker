"""Third-party boundary tests use only synthetic data in TemporaryDirectory."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'windows'))
from product_version import INSTALLATION_ID, OWNER_MARKER
spec = importlib.util.spec_from_file_location('installer_fixtures', ROOT/'tools/prepare_installer_fixtures.py')
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)


class InstallerSafetyTests(unittest.TestCase):
    def test_unknown_windows_reparse_point_is_not_a_verified_destination(self):
        import wow_detection
        with patch.object(Path, 'is_symlink', return_value=False), \
                patch.object(Path, 'lstat', return_value=SimpleNamespace(st_file_attributes=0x400)):
            self.assertFalse(wow_detection.ordinary_path('/synthetic/unknown-reparse'))

    def test_permanent_guildos_boundary_exists(self):
        instructions = (ROOT/'AGENTS.md').read_text()
        for requirement in ('GuildOS is a separate third-party project',
                            'Under no circumstances', 'SavedVariables', 'STOP', 'every later version'):
            self.assertIn(requirement, instructions)

    def test_installer_payload_and_destinations_are_exact_product_allowlists(self):
        text = (ROOT/'installer/WoWForeverLevelTracker.iss').read_text()
        entries = [line for line in text.splitlines() if line.startswith('Source: ')]
        expected = {'WoWForeverLevelTracker.exe', 'SHA256SUMS.txt', 'product.json', OWNER_MARKER,
                    r'addon\GuildLevelTracker\GuildLevelTracker.toc', r'addon\GuildLevelTracker\Tracker.lua'}
        actual = {line.split('"')[1].removeprefix('{#PayloadDir}\\') for line in entries}
        self.assertEqual(actual, expected)
        for line in entries:
            self.assertNotIn('*', line)
            self.assertNotIn('GuildOS', line)
            self.assertNotIn('SavedVariables', line)
            destination = line.split('DestDir: "', 1)[1].split('"', 1)[0]
            self.assertIn(destination, ('{app}', r'{app}\addon\GuildLevelTracker'))
        self.assertNotIn('[InstallDelete]', text)
        self.assertNotIn('[UninstallDelete]', text)
        self.assertNotIn('recursesubdirs', text.casefold())

    def test_unknown_or_redirected_locations_are_rejected_before_install_and_uninstall(self):
        text = (ROOT/'installer/WoWForeverLevelTracker.iss').read_text()
        self.assertIn('AppId={#ProductId}', text)
        self.assertIn('DirExists(ExpandConstant(\'{app}\')) and not OwnedProductLocation', text)
        self.assertIn("Owner = '{#ProductId}'", text)
        self.assertIn('Result := SafeProductLocation and OwnedProductLocation;', text)
        for path in ('WoWForeverLevelTracker.exe', 'product.json', OWNER_MARKER,
                     r'addon\GuildLevelTracker\Tracker.lua', r'addon\GuildLevelTracker\GuildLevelTracker.toc'):
            self.assertIn("HasReparseParent(ExpandConstant('{app}\\" + path + "'))", text)
        self.assertIn('CompareText(Existing, Target)', text)  # Do not remove another installation's startup.

    def test_initialize_setup_does_not_expand_app_before_it_is_initialized(self):
        text = (ROOT/'installer/WoWForeverLevelTrackerQt.iss').read_text()
        initialize_setup = text.split('function InitializeSetup: Boolean;', 1)[1].split(
            'function PrepareToInstall', 1)[0]
        self.assertNotIn('{app}', initialize_setup)
        self.assertNotIn('OwnedQtLocation;', initialize_setup)
        self.assertIn("OwnedQtLocationAt(ExpandConstant('{localappdata}\\Programs\\PepeLevelTrackerQt'))",
                      initialize_setup)
        self.assertIn("LoadStringFromFile(Path + '\\installation-owner.txt', Owner)", text)
        self.assertIn('function OwnedQtLocation: Boolean;', text)

    def test_only_initialize_setup_uses_preinstall_ownership_capture(self):
        text = (ROOT/'installer/WoWForeverLevelTrackerQt.iss').read_text()
        self.assertIn('QtOwnedAtSetupStart := DirExists(ExpandConstant', text)
        self.assertIn('LegacyOwnedAtSetupStart := OwnedLegacyTkLocation;', text)
        self.assertIn("if DirExists(ExpandConstant('{app}')) and not OwnedQtLocation then", text)
        self.assertIn('Result := SafeQtLocation and OwnedQtLocation;', text)

    def test_synthetic_fixture_preservation_and_existing_destination_refusal(self):
        with tempfile.TemporaryDirectory() as folder:
            output = fixtures.create(Path(folder)/'fresh')
            self.assertGreater(fixtures.verify(output), 0)
            before = {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()}
            with self.assertRaises(ValueError):
                fixtures.create(output)
            self.assertEqual(before, {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()})
            sentinel = output/'Games/Client-A/Interface/AddOns/UnrelatedAddon/preserve.txt'
            sentinel.write_text('synthetic change')
            with self.assertRaisesRegex(ValueError, 'changed'):
                fixtures.verify(output)
