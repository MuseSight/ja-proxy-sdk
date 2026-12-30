import io
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
from ja_proxy_sdk import ProxyConfig, main


class TestProxyConfig(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(ProxyConfig('proxy.example:8080').as_requests(),
                         dict.fromkeys(('http','https'), 'http://proxy.example:8080'))

    def test_ipv4(self):
        self.assertEqual(ProxyConfig('192.0.2.8:65535').endpoint, '192.0.2.8:65535')

    def test_special(self):
        actual = ProxyConfig('proxy.example:80', 'a@b', 'x:/#%').as_requests()
        self.assertEqual(actual['https'], 'http://a%40b:x%3A%2F%23%25@proxy.example:80')

    def test_invalid_hosts(self):
        for value in ('', 'http://host:80', 'host/path:80', 'user@host:80', 'a..b:80',
                      'host:80?key=SECRET', '999.1.1.1:80', '-test:81', 'host:80\n'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ProxyConfig(value)

    def test_invalid_ports(self):
        for value in ('', '0', '01', '65536', '+80', ' eighty'):
            with self.assertRaises(ValueError):
                ProxyConfig('proxy.example:' + value)

    def test_auth(self):
        for values in [(None, 'p'), ('u', None), ('', 'x'), ('u:p', 'p'), ('a','b\n')]:
            with self.assertRaises(ValueError):
                ProxyConfig('host:80', *values)

    @patch.dict('os.environ', {'JA_PROXY_ENDPOINT':'host:80', 'JA_PROXY_USERNAME':'test',
                               'JA_PROXY_PASSWORD':'SECRET'}, clear=True)
    def test_redacted(self):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(main(), 0)
        self.assertNotIn('SECRET', repr(ProxyConfig.from_env()) + output.getvalue())

    @patch.dict('os.environ', {'JA_PROXY_ENDPOINT':'https://host:80/?token=SECRET'}, clear=True)
    def test_error_privacy(self):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(main(), 1)
        self.assertNotIn('SECRET', output.getvalue())
