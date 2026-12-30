import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from ja_proxy_sdk import error_main, explain_error


class TestErrorLookup(unittest.TestCase):
    def test_documented_categories(self):
        groups = {
            'service': 'INTERNAL_ERROR', 'input': 'INVALID_PARAMETER',
            'auth': 'INVALID_KEY UNAVAILABLE_KEY ACCESS_DENY API_AUTH_DENY KEY_BLOCK',
            'rate': 'REQUEST_LIMIT_EXCEEDED DELETE_LIMIT_EXCEEDED',
            'balance': 'BALANCE_INSUFFICIENT',
            'capacity': 'NO_AVAILABLE_CHANNEL NO_RESOURCE_FOUND',
            'operation': 'FAILED_OPERATION',
            'quota': 'EXTRACT_LIMIT_EXCEEDED IP_WHITELIST_LIMIT_EXCEEDED',
        }
        for category, codes in groups.items():
            for code in codes.split():
                with self.subTest(code=code):
                    result = explain_error(code)
                    self.assertEqual((result.code, result.category), (code, category))
                    self.assertTrue(result.advice.strip())
                    self.assertTrue(result.advice.isascii())

    def test_normalization(self):
        self.assertEqual(explain_error('  api_auth_deny  '), explain_error('API_AUTH_DENY'))

    def test_unknown_and_http_status(self):
        for value in ('', 'UNKNOWN', 407, '407', None, {'code':'INVALID_KEY'}):
            self.assertIsNone(explain_error(value))

    def run_cli(self, *args):
        text = io.StringIO()
        with redirect_stdout(text), redirect_stderr(text):
            status = error_main(list(args))
        return status, text.getvalue()

    @patch('socket.socket', side_effect=AssertionError('unexpected network'))
    @patch('os.getenv', side_effect=AssertionError('unexpected env read'))
    def test_offline(self, *_):
        status, text = self.run_cli('EXTRACT_LIMIT_EXCEEDED')
        self.assertEqual(status, 0)
        self.assertIn('[quota]', text)
        self.assertIn('Extraction quota exceeded', text)

    def test_never_echo_raw_input(self):
        for args, expected in [(('https://example.org?key=SECRET',), 1),
                               (('API_AUTH_DENY', 'SECRET'), 2)]:
            status, text = self.run_cli(*args)
            self.assertEqual(status, expected)
            self.assertNotIn('SECRET', text)

    def test_usage(self):
        self.assertEqual(self.run_cli('--help')[0], 0)
        self.assertEqual(self.run_cli()[0], 2)
