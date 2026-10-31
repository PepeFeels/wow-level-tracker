import json
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import Mock, patch
from PIL import Image

from receiver import enrollment as e
from panel import staging_discord as p


class StagingPanelTests(unittest.TestCase):
    @staticmethod
    def fake_render(owners, output_path):
        Path(output_path).write_bytes(b"synthetic-png")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.db = root / "staging.db"
        self.state = root / "panel-state"
        self.state.mkdir(mode=0o700)
        self.secret = root / "membership-bot-token"
        self.secret.write_text("synthetic-token", encoding="ascii")
        e.init_enrollment_test_db(self.db)
        for name, owner, public in (("PublicMage", 123, 1), ("PrivateDruid", 456, 0)):
            code = e.issue_authorization(self.db, principal=e.Principal(owner, 789),
                                         name=name, realm="Synthetic", session_reference="test")
            status, _ = e.redeem(self.db, {"name": name, "realm": "Synthetic",
                                           "code": code, "session_reference": "test"})
            self.assertEqual(status, 200)
            with e.database(self.db) as con:
                con.execute("UPDATE characters SET class_name=?,level=?,is_public=? WHERE name=?",
                            ("MAGE" if public else "DRUID", 12, public, name))

    def test_only_explicit_public_active_rows_are_rendered(self):
        self.assertEqual(p.public_characters(self.db),
                         [{"name": "PublicMage", "class": "MAGE", "level": 12}])
        with patch.object(p, "render_panel", side_effect=self.fake_render) as render, patch.object(p, "_send", return_value="123456789012345678"):
            count, message = p.run(self.db, self.state, self.secret)
        self.assertEqual((count, message), (1, "123456789012345678"))
        self.assertEqual(render.call_args.args[0][0]["characters"],
                         [{"name": "PublicMage", "class": "MAGE", "level": 12}])
        self.assertNotIn("PrivateDruid", json.dumps(render.call_args.args[0]))
        self.assertEqual(json.loads((self.state / "message.json").read_text())["message_id"], message)

    def test_second_run_edits_same_message(self):
        with patch.object(p, "render_panel", side_effect=self.fake_render), patch.object(p, "_send", return_value="123456789012345678") as send:
            p.run(self.db, self.state, self.secret)
            p.run(self.db, self.state, self.secret)
        self.assertIsNone(send.call_args_list[0].args[2])
        self.assertEqual(send.call_args_list[1].args[2], "123456789012345678")

    def test_uncertain_first_post_does_not_retry(self):
        with patch.object(p, "render_panel", side_effect=self.fake_render), patch.object(p, "_send", side_effect=RuntimeError("network")) as send:
            with self.assertRaises(RuntimeError):
                p.run(self.db, self.state, self.secret)
            with self.assertRaisesRegex(RuntimeError, "manual reconciliation"):
                p.run(self.db, self.state, self.secret)
        send.assert_called_once()

    def test_private_only_renders_empty_panel(self):
        with e.database(self.db) as con:
            con.execute("UPDATE characters SET is_public=0")
        with patch.object(p, "render_panel", side_effect=self.fake_render) as render, patch.object(p, "_send", return_value="123456789012345678"):
            count, _ = p.run(self.db, self.state, self.secret)
        self.assertEqual(count, 0)
        self.assertEqual(render.call_args.args[0], [])

    def test_actual_png_from_synthetic_public_character(self):
        with patch.object(p, "_send", return_value="123456789012345678"):
            p.run(self.db, self.state, self.secret)
        with Image.open(self.state / "panel.png") as image:
            image.verify()
        with Image.open(self.state / "panel.png") as image:
            self.assertEqual(image.width, 1200)

    def test_revoked_public_character_is_not_selected(self):
        with e.database(self.db) as con:
            con.execute("UPDATE character_registrations SET unregistered_at='2099-10-31T00:00:00+00:00' "
                        "WHERE character_id=(SELECT character_id FROM characters WHERE name='PublicMage')")
        self.assertEqual(p.public_characters(self.db), [])

    def test_rejects_foreign_state_and_database_symlink(self):
        (self.state / "message.json").write_text(json.dumps({"channel_id": "999", "status": "ready",
                                                              "message_id": "123456789012345678"}))
        with self.assertRaises(ValueError):
            p.run(self.db, self.state, self.secret)
        link = Path(self.temp.name) / "linked.db"
        try:
            link.symlink_to(self.db)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError):
            p.public_characters(link)

    def test_http_post_and_patch_are_confined_to_staging_channel(self):
        response = Mock(status=200)
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = json.dumps({"id": "123456789012345678",
                                                 "channel_id": p.CHANNEL_ID}).encode()
        with patch.object(p.urllib.request, "build_opener") as build:
            build.return_value.open.return_value = response
            self.assertEqual(p._send("synthetic-token", b"png", None), "123456789012345678")
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.get_method(), "POST")
            self.assertEqual(request.get_header("User-agent"), "WoWLevelTracker-Staging/0.2.0")
            self.assertTrue(request.full_url.endswith("/channels/" + p.CHANNEL_ID + "/messages"))
            self.assertIn(b'"parse": []', request.data)
            self.assertIn(b"attachment://panel.png", request.data)
            p._send("synthetic-token", b"png", "123456789012345678")
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.get_method(), "PATCH")
            self.assertEqual(request.get_header("User-agent"), "WoWLevelTracker-Staging/0.2.0")
            self.assertTrue(request.full_url.endswith("/messages/123456789012345678"))

    def test_discord_http_rejections_report_only_safe_diagnostics(self):
        cases = (
            (400, 50035, "Invalid Form Body"),
            (401, 0, "401: Unauthorized"),
            (403, 50013, "Missing Permissions"),
            (404, 10003, "Unknown Channel"),
            (429, 0, "You are being rate limited."),
        )
        for status, code, message in cases:
            with self.subTest(status=status):
                body = json.dumps({"code": code, "message": message,
                                   "errors": {"secret": "synthetic-private-data"}}).encode()
                error = HTTPError("https://discord.com/secret", status, "synthetic-token",
                                  {"Authorization": "Bot synthetic-token"}, BytesIO(body))
                with patch.object(p.urllib.request, "build_opener") as build:
                    build.return_value.open.side_effect = error
                    with self.assertRaises(RuntimeError) as raised:
                        p._send("synthetic-token", b"png", None)
                diagnostic = str(raised.exception)
                self.assertIn(f"POST HTTP rejection: HTTP {status}, Discord code {code}, {message}", diagnostic)
                self.assertNotIn("synthetic-token", diagnostic)
                self.assertNotIn("synthetic-private-data", diagnostic)
                self.assertNotIn("Authorization", diagnostic)

    def test_unrecognized_discord_error_text_is_not_logged(self):
        body = json.dumps({"code": 50035, "message": "token=synthetic-token private-name"}).encode()
        error = HTTPError("https://discord.com/secret", 400, "secret", {}, BytesIO(body))
        with patch.object(p.urllib.request, "build_opener") as build:
            build.return_value.open.side_effect = error
            with self.assertRaises(RuntimeError) as raised:
                p._send("synthetic-token", b"png", None)
        self.assertIn("HTTP 400, Discord code 50035", str(raised.exception))
        self.assertNotIn("synthetic-token", str(raised.exception))
        self.assertNotIn("private-name", str(raised.exception))

    def test_server_error_after_post_is_uncertain(self):
        error = HTTPError("https://discord.com/secret", 503, "secret", {},
                          BytesIO(json.dumps({"code": 0, "message": "private-name"}).encode()))
        with patch.object(p.urllib.request, "build_opener") as build:
            build.return_value.open.side_effect = error
            with self.assertRaisesRegex(RuntimeError, "POST outcome uncertain after HTTP response: HTTP 503") as raised:
                p._send("synthetic-token", b"png", None)
        self.assertNotIn("private-name", str(raised.exception))

    def test_malformed_success_response_is_uncertain(self):
        response = Mock(status=200)
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b"not-json"
        with patch.object(p.urllib.request, "build_opener") as build:
            build.return_value.open.return_value = response
            with self.assertRaisesRegex(RuntimeError, "POST response invalid; outcome uncertain"):
                p._send("synthetic-token", b"png", None)

    def test_network_error_after_possible_post_preserves_pending_state(self):
        with patch.object(p, "render_panel", side_effect=self.fake_render), \
             patch.object(p.urllib.request, "build_opener") as build:
            build.return_value.open.side_effect = URLError("synthetic-token secret endpoint")
            with self.assertRaisesRegex(RuntimeError, "POST network failure; outcome uncertain") as raised:
                p.run(self.db, self.state, self.secret)
            with self.assertRaisesRegex(RuntimeError, "manual reconciliation"):
                p.run(self.db, self.state, self.secret)
        self.assertNotIn("synthetic-token", str(raised.exception))
        self.assertEqual(build.return_value.open.call_count, 1)
        self.assertEqual(json.loads((self.state / "message.json").read_text())["status"], "pending")

    def test_unexpected_discord_channel_blocks_first_message_state(self):
        response = Mock(status=200)
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = json.dumps({"id": "123456789012345678",
                                                 "channel_id": "999"}).encode()
        with patch.object(p, "render_panel", side_effect=self.fake_render), \
             patch.object(p.urllib.request, "build_opener") as build:
            build.return_value.open.return_value = response
            with self.assertRaisesRegex(RuntimeError, "unexpected message"):
                p.run(self.db, self.state, self.secret)
        self.assertEqual(json.loads((self.state / "message.json").read_text())["status"], "pending")

    def test_invalid_public_row_stops_before_discord_request(self):
        with e.database(self.db) as con:
            con.execute("UPDATE characters SET level=61 WHERE name='PublicMage'")
        with patch.object(p, "_send") as send:
            with self.assertRaisesRegex(ValueError, "Invalid public character"):
                p.run(self.db, self.state, self.secret)
        send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
