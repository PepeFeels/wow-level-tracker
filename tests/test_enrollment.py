"""Synthetic Phase 1 tests. No Discord, game files, or live databases."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

from receiver import enrollment as e
from receiver.isolated_receiver import create_handler, digest, init_test_db


class EnrollmentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "synthetic.db"
        e.init_enrollment_test_db(self.path)

    def auth(self, name="Druid", realm="Realm", user=123, session="synthetic-session"):
        code = e.issue_authorization(self.path, principal=e.Principal(user, 456),
            name=name, realm=realm, session_reference=session)
        return dict(name=name, realm=realm, code=code, session_reference=session)

    def snapshot(self):
        with e.database(self.path) as con:
            return {table: [tuple(r) for r in con.execute("SELECT * FROM " + table)]
                    for table in ("characters", "character_registrations", "client_tokens")}

    def used(self, payload):
        with e.database(self.path) as con:
            return con.execute("SELECT used_at FROM enrollment_authorizations WHERE code_hash=?",
                               (digest(payload["code"]),)).fetchone()[0]

    def legacy(self, count, user="123"):
        with e.database(self.path) as con:
            for i in range(count):
                con.execute("""INSERT INTO characters
                    (name,realm,claimed_by,level,updated_at,is_public)
                    VALUES (?, 'Realm', ?, 25, '2026-01-01', 1)""",
                    ("Legacy" + str(i), user))

    def test_bound_private_enrollment_ignores_request_identity(self):
        data = self.auth(name="\u00c9owyn", realm="R\u00eaalm")
        data.update(discord_user_id="outsider", guild_id=999,
                    member_verified=True, ownership_verified=True)
        status, body = e.redeem(self.path, data)
        self.assertEqual((status, body["status"]), (200, "claimed"))
        with e.database(self.path) as con:
            row = con.execute("SELECT * FROM characters").fetchone()
            self.assertEqual((row["claimed_by"], row["is_public"]), ("123", 0))
            self.assertEqual(con.execute("SELECT token_hash FROM client_tokens").fetchone()[0],
                             digest(body["client_token"]))
            auth = con.execute("SELECT * FROM enrollment_authorizations").fetchone()
            self.assertEqual((auth["discord_user_id"], auth["guild_id"], auth["purpose"]),
                             ("123", "456", "enroll"))
            self.assertNotEqual(auth["code_hash"], data["code"])
            self.assertIsNotNone(auth["used_at"])

    def test_substitution_and_session_purpose_rejected_without_consumption(self):
        data = self.auth(name="\u00c9owyn", realm="R\u00eaalm")
        for change in ({"name": "Other"}, {"realm": "Other"},
                       {"name": "E\u0301owyn"}, {"realm": "Re\u0302alm"},
                       {"session_reference": "other"}, {"purpose": "recover"}):
            with self.subTest(change=change):
                self.assertEqual(e.redeem(self.path, {**data, **change})[0], 403)
                self.assertIsNone(self.used(data))
                self.assertEqual(self.snapshot()["characters"], [])

    def test_invalid_expired_reused_and_malformed(self):
        data = self.auth()
        self.assertEqual(e.redeem(self.path, {**data, "code": "bad"}),
                         (403, {"status": "invalid_claim"}))
        for invalid in ([], {}, {**data, "session_reference": ""}):
            self.assertEqual(e.redeem(self.path, invalid)[0], 400)
        with e.database(self.path) as con:
            con.execute("UPDATE enrollment_authorizations SET expires_at=?",
                        ((datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat(),))
        self.assertEqual(e.redeem(self.path, data), (403, {"status": "claim_expired"}))
        self.assertIsNone(self.used(data))
        good = self.auth(name="Hunter")
        self.assertEqual(e.redeem(self.path, good)[0], 200)
        before = self.snapshot()
        self.assertEqual(e.redeem(self.path, good), (409, {"status": "claim_already_used"}))
        self.assertEqual(self.snapshot(), before)

    def test_five_then_sixth_and_no_double_count(self):
        for i in range(5):
            self.assertEqual(e.redeem(self.path, self.auth(name="Char"+str(i)))[0], 200)
        sixth = self.auth(name="Sixth")
        before = self.snapshot()
        self.assertEqual(e.redeem(self.path, sixth),
                         (403, {"status": "character_limit_reached"}))
        self.assertIsNone(self.used(sixth))
        self.assertEqual(self.snapshot(), before)
        with e.database(self.path) as con:
            self.assertEqual(e.active_count(con, "123"), 5)

    def test_legacy_slots_and_owned_records_preserved(self):
        self.legacy(4)
        before = self.snapshot()["characters"]
        self.assertEqual(e.redeem(self.path, self.auth())[0], 200)
        self.assertEqual(self.snapshot()["characters"][:4], before)
        self.assertEqual(e.redeem(self.path, self.auth(name="Sixth"))[0], 403)
        with e.database(self.path) as con:
            self.assertEqual(e.active_count(con, "123"), 5)

    def test_legacy_over_limit_preserved(self):
        self.legacy(6)
        before = self.snapshot()
        self.assertEqual(e.redeem(self.path, self.auth()),
                         (403, {"status": "character_limit_reached"}))
        self.assertEqual(self.snapshot(), before)

    def test_duplicate_same_or_other_owner_changes_nothing(self):
        self.legacy(1)
        with e.database(self.path) as con:
            con.execute("""INSERT INTO client_tokens VALUES
                (?, 'Legacy0','Realm','2026-01-01',NULL)""", (digest("synthetic-old"),))
        before = self.snapshot()
        for user in (123, 999):
            data = self.auth(name="Legacy0", user=user)
            self.assertEqual(e.redeem(self.path, data), (403, {"status": "already_claimed"}))
            self.assertIsNone(self.used(data))
            self.assertEqual(self.snapshot(), before)

    def test_unclaimed_identity_data_preserved_and_old_tokens_revoked(self):
        with e.database(self.path) as con:
            con.execute("""INSERT INTO characters
                (name,realm,class_name,level,updated_at,is_public)
                VALUES ('Druid','Realm','DRUID',25,'2026-01-01',1)""")
            cid = con.execute("SELECT character_id FROM characters").fetchone()[0]
            con.execute("INSERT INTO client_tokens VALUES (?, 'Druid','Realm','old',NULL)",
                        (digest("synthetic-old"),))
        status, body = e.redeem(self.path, self.auth())
        self.assertEqual(status, 200)
        with e.database(self.path) as con:
            row = con.execute("""SELECT character_id,class_name,level,updated_at,is_public
                FROM characters""").fetchone()
            self.assertEqual(tuple(row), (cid, "DRUID", 25, "2026-01-01", 0))
            active = con.execute("SELECT token_hash FROM client_tokens WHERE revoked_at IS NULL").fetchall()
            self.assertEqual([r[0] for r in active], [digest(body["client_token"])])

    def race(self, payloads):
        barrier = threading.Barrier(len(payloads))
        def worker(data):
            barrier.wait(timeout=5)
            return e.redeem(self.path, data)
        with ThreadPoolExecutor(max_workers=len(payloads)) as pool:
            return list(pool.map(worker, payloads))

    def test_concurrent_fifth_slot(self):
        self.legacy(4)
        results = self.race([self.auth(name="A"), self.auth(name="B")])
        self.assertEqual(sorted(r[0] for r in results), [200, 403])
        self.assertIn((403, {"status": "character_limit_reached"}), results)
        with e.database(self.path) as con:
            self.assertEqual(e.active_count(con, "123"), 5)
            self.assertEqual(con.execute(
                "SELECT COUNT(*) FROM enrollment_authorizations WHERE used_at IS NOT NULL"
            ).fetchone()[0], 1)

    def test_concurrent_same_character(self):
        results = self.race([self.auth(user=123), self.auth(user=999)])
        self.assertEqual(sorted(r[0] for r in results), [200, 403])
        self.assertIn((403, {"status": "already_claimed"}), results)
        self.assertEqual(len(self.snapshot()["character_registrations"]), 1)
        self.assertEqual(len(self.snapshot()["client_tokens"]), 1)

    def test_concurrent_same_authorization(self):
        data = self.auth()
        results = self.race([data, data])
        self.assertEqual(sorted(r[0] for r in results), [200, 409])
        self.assertEqual(len(self.snapshot()["character_registrations"]), 1)
        self.assertEqual(len(self.snapshot()["client_tokens"]), 1)

    def test_rollback_after_character_registration_consumption_and_revocation(self):
        with e.database(self.path) as con:
            con.execute("INSERT INTO characters(name,realm,is_public) VALUES ('Druid','Realm',1)")
            con.execute("INSERT INTO client_tokens VALUES (?, 'Druid','Realm','old',NULL)",
                        (digest("synthetic-old"),))
        data = self.auth()
        before = self.snapshot()
        with patch.object(e.secrets, "token_urlsafe", side_effect=RuntimeError("injected")):
            with self.assertRaisesRegex(RuntimeError, "injected"):
                e.redeem(self.path, data)
        self.assertEqual(self.snapshot(), before)
        self.assertIsNone(self.used(data))

    def test_original_owner_reservation_constraints(self):
        self.assertEqual(e.redeem(self.path, self.auth())[0], 200)
        with e.database(self.path) as con:
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("UPDATE character_registrations SET original_owner='999'")
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("DELETE FROM character_registrations")
            # Synthetic future inactive state only; no unregister operation exists.
            con.execute("UPDATE character_registrations SET unregistered_at=registered_at")
            self.assertEqual(e.active_count(con, "123"), 0)
        for user in (123, 999):
            self.assertEqual(e.redeem(self.path, self.auth(user=user)),
                             (403, {"status": "already_claimed"}))

    def test_schema_boundaries_and_generic_codes(self):
        old = self.path.with_name("legacy.db")
        init_test_db(old)
        before = old.read_bytes()
        with self.assertRaises(ValueError):
            e.create_enrollment_handler(old)
        with self.assertRaises(FileExistsError):
            e.init_enrollment_test_db(old)
        self.assertEqual(old.read_bytes(), before)
        with self.assertRaises(ValueError):
            create_handler(self.path)
        with self.assertRaises(ValueError):
            init_test_db(self.path)
        with e.database(self.path) as con:
            con.execute("""INSERT INTO claim_codes VALUES
                (?, '123','now','later',NULL,NULL,NULL)""", (digest("synthetic-generic"),))
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("""INSERT INTO enrollment_authorizations
                    (code_hash,discord_user_id,guild_id,intended_name,intended_realm,
                     purpose,session_reference,created_at,expires_at)
                    VALUES ('x','123','456','Druid','Realm','recover','s','now','later')""")
        data = self.auth()
        self.assertEqual(e.redeem(self.path, {**data, "code": "synthetic-generic"}),
                         (403, {"status": "invalid_claim"}))
        with e.database(self.path) as con:
            con.execute("DROP INDEX registration_owner")
        with self.assertRaises(ValueError):
            e.redeem(self.path, data)

    def test_principal_validation_and_lifetime(self):
        for principal in (None, {"discord_user_id":123}, e.Principal(True,456)):
            with self.assertRaises(ValueError):
                e.issue_authorization(self.path, principal=principal, name="A",
                    realm="Realm", session_reference="s")
        for ttl in (True, 0, 901):
            with self.assertRaises(ValueError):
                e.issue_authorization(self.path, principal=e.Principal(123,456),
                    name="A", realm="Realm", session_reference="s", ttl_seconds=ttl)

    def test_http_route_is_separate_and_errors_closed(self):
        server = ThreadingHTTPServer(("127.0.0.1",0), e.create_enrollment_handler(self.path))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def post(route, payload):
            req = urllib.request.Request(
                f"http://127.0.0.1:{server.server_port}"+route,
                data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"})
            try:
                with urllib.request.urlopen(req, timeout=3) as response:
                    return response.status, json.load(response)
            except urllib.error.HTTPError as error:
                with error:
                    return error.code, json.load(error)
        self.assertEqual(post("/claim", {}), (404, {"status":"not_found"}))
        self.assertEqual(post("/enroll", []), (400, {"status":"invalid_request"}))
        self.assertEqual(post("/enroll", self.auth())[0], 200)
