"""Synthetic parser/package checks; Lua execution skips if no runtime is installed."""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "windows"))
from level_client_candidate import parse_characters, parse_claims

spec = importlib.util.spec_from_file_location("build_addon_beta", ROOT / "tools/build_addon_beta.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
FIXTURES = ROOT / "tests/fixtures/addon_beta"


class AddonBetaTests(unittest.TestCase):
    def test_login_and_level_up_fixture_contract(self):
        first = parse_characters((FIXTURES / "login.lua").read_text(encoding="utf-8"))
        later = parse_characters((FIXTURES / "level_up.lua").read_text(encoding="utf-8"))
        self.assertEqual(first, [dict(name="Druid", realm="Test-Realm", **{"class":"DRUID"}, level=19)])
        self.assertEqual(later, [{**first[0], "level":20}])

    def test_multiple_unicode_characters_and_no_claims(self):
        text = (FIXTURES / "multiple_unicode.lua").read_text(encoding="utf-8")
        records = parse_characters(text)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[1], dict(name="Éowyn", realm="Rêalm", **{"class":"HUNTER"}, level=8))
        self.assertEqual(parse_claims(text), [])

    def test_malformed_fixture_is_rejected(self):
        self.assertEqual(parse_characters((FIXTURES / "malformed.lua").read_text()), [])

    def test_manifest_references_and_unverified_interface(self):
        folder = ROOT / "addon/GuildLevelTracker"
        toc = (folder / "GuildLevelTracker.toc").read_text()
        self.assertIn("## SavedVariables: GuildLevelTrackerDB", toc)
        self.assertIn("## Version: 0.1.0-beta", toc)
        self.assertIn("## Interface: 16001", toc)
        references = [line.strip() for line in toc.splitlines()
                      if line.strip() and not line.startswith("#")]
        self.assertEqual(references, ["Tracker.lua"])
        for name in references:
            self.assertTrue((folder / name).is_file())

    def test_candidate_events_and_commands_are_declared(self):
        # Static wiring check only. Does not establish API/runtime compatibility.
        lua = (ROOT / "addon/GuildLevelTracker/Tracker.lua").read_text()
        for event in ("ADDON_LOADED", "PLAYER_LOGIN", "PLAYER_ENTERING_WORLD", "PLAYER_LEVEL_UP"):
            self.assertIn('"' + event + '"', lua)
        self.assertIn('SLASH_WLT1 = "/wlt"', lua)
        self.assertIn('message == "status"', lua)
        self.assertIn("/wlt help", lua)

    def test_allowlisted_package_and_checksum_are_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, hash_a = builder.build(Path(tmp) / "a")
            b, hash_b = builder.build(Path(tmp) / "b")
            self.assertEqual(a.name, "WoWForeverLevelTracker-Addon-v0.1.0-beta.zip")
            self.assertEqual(hash_a, hash_b)
            self.assertEqual(hash_a, hashlib.sha256(a.read_bytes()).hexdigest())
            with zipfile.ZipFile(a) as bundle:
                self.assertIsNone(bundle.testzip())
                self.assertEqual(sorted(bundle.namelist()), sorted(
                    "GuildLevelTracker/" + name for name in builder.FILES))
                for name in bundle.namelist():
                    self.assertEqual(bundle.read(name),
                        (ROOT / "addon" / name).read_bytes())
            manifest = (a.parent / "SHA256SUMS.txt").read_text()
            self.assertEqual(manifest, hash_a + "  " + a.name + "\n")
            with self.assertRaises(FileExistsError):
                builder.build(a.parent)

    def test_duplicate_fixtures_are_rejected_in_both_orders(self):
        # Both client and addon must refuse ambiguous identities.
        legacy = (FIXTURES / "duplicate_legacy_first.lua").read_text()
        canonical = (FIXTURES / "duplicate_canonical_first.lua").read_text()
        self.assertEqual(parse_characters(legacy), [])
        self.assertEqual(parse_characters(canonical), [])
        self.assertEqual(legacy.count('["name"] = "Druid"'), 2)
        self.assertEqual(canonical.count('["name"] = "Druid"'), 2)

    def run_lua_scenario(self, scenario, fixture=None):
        # Any host Lua is only a synthetic diagnostic, never target compatibility.
        lua = os.environ.get("WLT_TEST_LUA") or next((shutil.which(name) for name in
                    ("lua5.1", "lua5.2", "lua5.3", "lua5.4", "lua", "luajit")
                    if shutil.which(name)), None)
        if lua is None:
            self.skipTest("No Lua runtime installed; target Lua version is also unverified")
        command = [lua, str(ROOT / "tests/addon_beta_harness.lua"),
                   str(ROOT / "addon/GuildLevelTracker/Tracker.lua"), scenario]
        if fixture:
            command.append(str(FIXTURES / fixture))
        return subprocess.run(command, capture_output=True, text=True,
                              encoding="utf-8", check=True, timeout=10)

    def test_actual_lua_login_levels_and_unicode(self):
        result = self.run_lua_scenario("normal")
        records = parse_characters(result.stdout)
        self.assertEqual(len(records), 2)
        self.assertEqual([row["level"] for row in records], [20, 8])
        self.assertEqual(parse_claims(result.stdout), [])

    def test_actual_lua_preserves_legacy_key_extra_fields_and_other_characters(self):
        self.run_lua_scenario("legacy")

    def test_actual_lua_refuses_duplicates_in_both_serialization_orders(self):
        for fixture in ("duplicate_legacy_first.lua", "duplicate_canonical_first.lua"):
            self.run_lua_scenario("duplicate", fixture)

    def test_actual_lua_validates_historical_levels_and_progression(self):
        self.run_lua_scenario("historical")

    def test_actual_lua_event_failure_survives_status_refresh(self):
        self.run_lua_scenario("health")

    def test_actual_lua_preserves_malformed_or_occupied_records(self):
        self.run_lua_scenario("malformed")
