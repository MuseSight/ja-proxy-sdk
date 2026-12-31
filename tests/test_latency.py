import io
import unittest
from decimal import Decimal
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from ja_proxy_sdk import latency_main, summarize_latency


class LatencyTests(unittest.TestCase):
    def test_example(self):
        a = summarize_latency([400]*90 + [900]*8, timeouts=2, other_failures=0, deadline_ms=1000)
        b = summarize_latency([400]*88, timeouts=12, other_failures=0, deadline_ms=1000)
        self.assertEqual((a.p95_ms, b.p95_ms), (900, 400))
        self.assertEqual((a.on_time_rate, b.on_time_rate), (Decimal('0.98'), Decimal('0.88')))

    def test_nearest_rank(self):
        result = summarize_latency(range(100, 0, -1), timeouts=0, other_failures=0, deadline_ms=50)
        self.assertEqual((result.p50_ms, result.p95_ms, result.p99_ms, result.on_time), (50, 95, 99, 50))

    def test_does_not_mutate_or_drop_failures(self):
        values = [12, 0, 2]
        r = summarize_latency(values, timeouts=1, other_failures=1, deadline_ms=2)
        self.assertEqual(values, [12, 0, 2])
        self.assertEqual((r.attempts, r.valid, r.on_time), (5, 3, 2))
        self.assertEqual(r.timeout_rate, Decimal('0.2'))
        self.assertEqual(r.on_time_rate, Decimal('0.4'))

    def test_no_valid_response(self):
        result = summarize_latency([], timeouts=1, other_failures=1, deadline_ms=1)
        self.assertEqual((result.p50_ms, result.p95_ms, result.p99_ms), (None, None, None))
        self.assertEqual(result.on_time_rate, 0)

    def test_invalid(self):
        for args in [([], 0, 0, 1), ([1], -1, 0, 1), ([2], 0, True, 1), ([0], 1, 1, 0),
                     ([-1], 0, 0, 1), ([1.5], 0, 0, 1), ([False], 0, 0, 1), (None, 1, 0, 1),
                     ('123', 1, 0, 1), (b'5', 1, 0, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                summarize_latency(args[0], timeouts=args[1], other_failures=args[2], deadline_ms=args[3])

    @patch('socket.socket', side_effect=AssertionError('unexpected network'))
    def test_cli(self, _):
        out = io.StringIO()
        with redirect_stdout(out):
            latency_main('--valid-ms 100 200 900 --timeouts 1 --other-failures 1 --deadline-ms 200'.split())
            latency_main('--timeouts 1 --other-failures 0 --deadline-ms 100'.split())
        self.assertIn('40.00% (2/5)', out.getvalue())
        self.assertIn('P95: 900 ms', out.getvalue())
        self.assertIn('P95: N/A', out.getvalue())

    def test_cli_rejects_empty(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ctx:
            latency_main('--timeouts 0 --other-failures 0 --deadline-ms 1'.split())
        self.assertEqual(ctx.exception.code, 2)
