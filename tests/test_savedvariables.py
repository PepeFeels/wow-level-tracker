"""Synthetic adversarial data tests; no real data, credentials or network."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
import level_client_candidate as client
from savedvariables import (MAX_BYTES, SavedVariablesError, read_database,
                            characters_from_database, read_file)

RECORD = '["name"]="Druid", ["realm"]="Realm", ["class"]="DRUID", ["level"]=19'

def document(record=RECORD):
    return 'GuildLevelTrackerDB = { ["characters"] = { ["key"] = {' + record + '} } }'

class SavedVariablesTests(unittest.TestCase):
    def assert_stopped(self, text):
        sender = Mock(side_effect=AssertionError('Unexpected request'))
        tokens = {'Druid|Realm': 'SYNTHETIC_TOKEN'}
        with self.assertRaises(SystemExit):
            client.process(text, tokens=tokens, endpoint='http://127.0.0.1:1',
                           token_path=Path('never-created.dpapi'), sender=sender)
        sender.assert_not_called()
        self.assertEqual(tokens, {'Druid|Realm': 'SYNTHETIC_TOKEN'})

    def test_duplicate_orders_stop_before_any_request(self):
        fixtures = Path(__file__).parent / 'fixtures/addon_beta'
        for name in ('duplicate_legacy_first.lua', 'duplicate_canonical_first.lua'):
            with self.subTest(name=name):
                text = (fixtures / name).read_text(encoding='utf-8')
                self.assertEqual(client.parse_characters(text), [])
                self.assert_stopped(text)

    def test_numeric_prefixes_and_non_integer_values_stop(self):
        for value in ('19.5', '19e1', '19.0', '19evil', '-1', '0', '61', 'true', '"19"', 'nil'):
            with self.subTest(value=value):
                self.assert_stopped(document(RECORD.replace('=19', '=' + value)))

    def test_one_bad_record_stops_whole_batch(self):
        text = document().replace('} } }', '}, ["bad"] = { ["name"]="Incomplete" } } }')
        self.assert_stopped(text)

    def test_duplicate_field_and_storage_keys_stop(self):
        self.assert_stopped(document(RECORD + ', ["level"]=20'))
        text = 'GuildLevelTrackerDB={characters={key={' + RECORD + '},key={' + RECORD + '}}}'
        self.assert_stopped(text)

    def test_outside_character_table_is_not_uploaded(self):
        text = 'GuildLevelTrackerDB={characters={}, other={key={' + RECORD + '}}}'
        self.assertEqual(client.parse_characters(text), [])
        self.assert_stopped(text)

    def test_nested_extras_do_not_hide_valid_records(self):
        text = document(RECORD + ', extra={ nested={ [1]=true, [2]=false }, note="a { brace }" }')
        parsed = characters_from_database(read_database(text))
        self.assertEqual(parsed, [dict(name='Druid', realm='Realm', **{'class':'DRUID'}, level=19)])

    def test_synthetic_addon_contract_shape_with_class_tokens_unicode_and_timestamp(self):
        # Hand-authored contract fixture only; never evidence of WoW serialization.
        text = r'''GuildLevelTrackerDB = {
            ["characters"] = {
                ["Test-Realm-Druid"] = {
                    ["name"] = "Druid", ["realm"] = "Test-Realm",
                    ["class"] = "DRUID", ["level"] = 19,
                    ["captured_at"] = "2026-10-25T12:00:00Z",
                },
                ["R\195\170alm-\195\137owyn"] = {
                    ["name"] = "\195\137owyn", ["realm"] = "R\195\170alm",
                    ["class"] = "HUNTER", ["level"] = 8,
                },
            },
        }'''
        parsed = characters_from_database(read_database(text))
        self.assertEqual(parsed, [
            {'name': 'Druid', 'realm': 'Test-Realm', 'class': 'DRUID', 'level': 19},
            {'name': '\u00c9owyn', 'realm': 'R\u00eaalm', 'class': 'HUNTER', 'level': 8},
        ])

    def test_legacy_installed_addon_shape_uses_class_token_and_ignores_claim_section(self):
        # Synthetic fixture mirrors the pre-Build-7 installed addon schema.
        text = r'''GuildLevelTrackerDB = {
            ["Test-Realm-Druid"] = {
                ["name"] = "Druid", ["realm"] = "Test-Realm",
                ["class"] = "Druid", ["classFile"] = "DRUID",
                ["level"] = 19, ["updatedAt"] = "2026-10-21 20:13:56",
            },
            ["claim"] = { ["Test-Realm-Druid"] = {
                ["code"] = "SYNTHETIC-CODE-ONLY", ["createdAt"] = "2026-10-21",
            } },
        }'''
        parsed = characters_from_database(read_database(text))
        self.assertEqual(parsed, [
            {'name': 'Druid', 'realm': 'Test-Realm', 'class': 'DRUID', 'level': 19},
        ])

    def test_legacy_addon_shape_fails_closed_on_bad_character_records(self):
        for record in (
            '{name="Druid",realm="Realm",class="Druid",level=19.5}',
            '{name="Druid",class="DRUID",level=19}',
        ):
            text = 'GuildLevelTrackerDB={ ["Realm-Druid"]=' + record + ' }'
            with self.subTest(record=record):
                with self.assertRaises(SavedVariablesError):
                    characters_from_database(read_database(text))

    def test_executable_trailing_truncated_and_wrong_root_stop(self):
        for text in (document() + '; os.execute("never")', document()[:-1],
                     document().replace('GuildLevelTrackerDB', 'OtherDB'),
                     document(RECORD + ', extra=function() end'),
                     document(RECORD + ', extra=someCall()'),
                     '--[[ unsupported comment ]]\n' + document()):
            with self.subTest(text=text):
                self.assert_stopped(text)

    def test_lua_decimal_utf8_escapes_and_comments(self):
        text = '-- synthetic\n' + document(RECORD.replace('Druid', r'\195\137owyn')) + '; -- end'
        self.assertEqual(client.parse_characters(text)[0]['name'], '\u00c9owyn')

    def test_control_and_identity_delimiter_rejected(self):
        for name in (r'Dru\010id', 'Dru|id', r'Dru\"id', r'Dru\\id'):
            with self.subTest(name=name):
                self.assert_stopped(document(RECORD.replace('Druid', name)))

    def test_malformed_claim_prevents_character_update(self):
        text = document().replace('} } }', '} }, claims={ ["Realm-Druid"]={code=42} } }')
        self.assert_stopped(text)

    def test_size_depth_and_field_limits(self):
        self.assert_stopped(document() + ' ' * MAX_BYTES)
        self.assert_stopped('GuildLevelTrackerDB=' + '{' * 34 + '}' * 34)
        self.assert_stopped('GuildLevelTrackerDB={' + ','.join('['+str(i)+']=0' for i in range(10001)) + '}')

    def test_read_file_is_bounded_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'synthetic.lua'
            original = b'\xef\xbb\xbf' + document().encode()
            path.write_bytes(original)
            self.assertEqual(len(client.parse_characters(read_file(path))), 1)
            self.assertEqual(path.read_bytes(), original)
            path.write_bytes(b'x' * (MAX_BYTES + 1))
            with self.assertRaises(SavedVariablesError):
                read_file(path)
            path.write_bytes(b'\xff')
            with self.assertRaises(SavedVariablesError):
                read_file(path)
