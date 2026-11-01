import threading
import unittest

import test_oauth_workflow as workflow_tests
from receiver import oauth_receiver as o


class VerificationRaceTests(unittest.TestCase):
    setUp = workflow_tests.WorkflowTests.setUp
    begin = workflow_tests.WorkflowTests.begin
    get = workflow_tests.WorkflowTests.get
    def test_failed_callback_is_terminal(self):
        for failure in ('exchange', 'identity', 'member', 'revoke'):
            with self.subTest(failure=failure):
                self.provider.failure = failure if failure != 'member' else None
                self.membership.check.side_effect = (
                    o.MembershipUnavailable('synthetic membership failure')
                    if failure == 'member' else None
                )
                data, handoff = self.begin()
                url, name, cookie = self.service.browser(data['login_id'])

                from urllib.parse import urlsplit, parse_qs
                query = parse_qs(urlsplit(url).query)
                self.provider.expected_challenge = query['code_challenge'][0]

                with self.assertRaises(o.Denied):
                    self.service.callback(
                        {
                            'state': query['state'][0],
                            'code': 'synthetic-code',
                        },
                        {name: cookie},
                    )

                with self.service.lock:
                    self.assertEqual(
                        self.service.logins[data['login_id']]['status'],
                        'failed',
                    )

                with self.assertRaises(o.Denied) as caught:
                    self.service.handoff(handoff)

                self.assertEqual(caught.exception.status, 403)
                self.assertEqual(
                    caught.exception.reason,
                    'login_failed_or_used',
                )

                self.provider.failure = None
                self.membership.check.side_effect = None

    def test_departure_during_verification_blocks_old_login(self):
        from urllib.parse import parse_qs, urlsplit

        data, handoff = self.begin()
        url, name, cookie = self.service.browser(data['login_id'])
        query = parse_qs(urlsplit(url).query)

        self.provider.expected_challenge = query['code_challenge'][0]

        entered = threading.Event()
        release = threading.Event()
        original_exchange = self.provider.exchange

        def slow_exchange(code, verifier):
            entered.set()
            if not release.wait(timeout=10):
                raise RuntimeError('Synthetic verification timed out')
            return original_exchange(code, verifier)

        self.provider.exchange = slow_exchange
        callback_errors = []

        def complete_callback():
            try:
                self.service.callback(
                    {
                        'state': query['state'][0],
                        'code': 'synthetic-code',
                    },
                    {name: cookie},
                )
            except Exception as exc:
                callback_errors.append(exc)

        thread = threading.Thread(target=complete_callback)
        thread.start()

        try:
            self.assertTrue(entered.wait(timeout=5))

            status, body = self.service.handoff(handoff)
            self.assertEqual((status, body['status']), (202, 'pending'))

            self.service.confirmed_departure('123')
            self.assertEqual(self.service.handoff(handoff)[0], 202)
        finally:
            release.set()
            thread.join(timeout=10)

        self.assertFalse(thread.is_alive())
        self.assertEqual(len(callback_errors), 1)
        self.assertIsInstance(callback_errors[0], o.Denied)
        self.assertEqual(
            callback_errors[0].reason,
            'new_authentication_required',
        )

        with self.service.lock:
            self.assertEqual(
                self.service.logins[data['login_id']]['status'],
                'failed',
            )

        with self.assertRaises(o.Denied) as caught:
            self.service.handoff(handoff)

        self.assertEqual(caught.exception.status, 403)

    def test_handoff_waits_while_callback_verifies(self):
        data, handoff = self.begin()

        status, headers, _ = self.get(data['browser_url'])
        self.assertEqual(status, 302)

        from urllib.parse import urlsplit, parse_qs

        query = {
            k: v[0]
            for k, v in parse_qs(
                urlsplit(headers['Location']).query
            ).items()
        }

        self.provider.expected_challenge = query['code_challenge']

        entered = threading.Event()
        release = threading.Event()
        original_exchange = self.provider.exchange

        def slow_exchange(code, verifier):
            entered.set()
            if not release.wait(timeout=5):
                raise RuntimeError('Synthetic verification timed out')
            return original_exchange(code, verifier)

        self.provider.exchange = slow_exchange

        callback_errors = []

        def complete_callback():
            try:
                self.service.callback(
                    {
                        'state': query['state'],
                        'code': 'synthetic-code',
                        'iss': 'https://discord.com',
                    },
                    {headers['Set-Cookie'].split('=')[0]:
                     headers['Set-Cookie'].split(';')[0].split('=', 1)[1]},
                )
            except Exception as exc:
                callback_errors.append(exc)

        thread = threading.Thread(target=complete_callback)
        thread.start()

        try:
            self.assertTrue(entered.wait(timeout=3))

            status, body = self.service.handoff(handoff)
            self.assertEqual(status, 202)
            self.assertEqual(body['status'], 'pending')
        finally:
            release.set()
            thread.join(timeout=5)

        self.assertFalse(thread.is_alive())
        self.assertEqual(callback_errors, [])

        status, body = self.service.handoff(handoff)
        self.assertEqual(status, 200)
        self.assertEqual(body['status'], 'authenticated')

        with self.assertRaises(o.Denied):
            self.service.handoff(handoff)
