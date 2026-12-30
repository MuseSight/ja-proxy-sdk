import io
import unittest
from contextlib import redirect_stdout, redirect_stderr
from decimal import Decimal
from unittest.mock import patch

from ja_proxy_sdk import summarize_trial, trial_main


class TrialTests(unittest.TestCase):
    def test_retries_are_not_new_tasks(self):
        a = summarize_trial(planned=100, attempts=120, valid=80, cost='8.00')
        self.assertEqual(a.completion_rate, Decimal('0.80'))
        self.assertEqual(a.attempts_per_valid, Decimal('1.5'))
        self.assertEqual(a.cost_per_valid, Decimal('0.10'))
        b = summarize_trial(planned=100, attempts=105, valid=95, cost=Decimal('8.55'))
        self.assertEqual(b.cost_per_valid, Decimal('0.09'))
        self.assertLess(b.cost_per_valid, a.cost_per_valid)

    def test_no_valid_results(self):
        for attempts in (0, 20):
            result = summarize_trial(planned=10, attempts=attempts, valid=0, cost='1.50')
            self.assertEqual(result.completion_rate, 0)
            self.assertIsNone(result.cost_per_valid)
            self.assertIsNone(result.attempts_per_valid)

    def test_free_trial_is_not_missing(self):
        self.assertEqual(summarize_trial(planned=2, attempts=1, valid=1, cost=0).cost_per_valid, 0)

    def test_counts(self):
        for values in ((0, 0, 0), (5, -1, 0), (5, 2, -1), (2, 5, 3), (2, 1, 2),
                       (True, 2, 1), (5, 2.5, 1), (5, 2, False)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                summarize_trial(planned=values[0], attempts=values[1], valid=values[2], cost='1')

    def test_invalid_cost(self):
        for cost in (True, 2.1, -2, '-1', '', '1,000', 'USD 3', 'inf', Decimal('NaN'), Decimal('Infinity')):
            with self.subTest(cost=cost), self.assertRaises(ValueError):
                summarize_trial(planned=1, attempts=2, valid=1, cost=cost)

    @patch('socket.socket', side_effect=AssertionError('unexpected network'))
    def test_cli(self, _):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(trial_main('--planned 100 --attempts 105 --valid 95 --cost 8.55'.split()), 0)
        self.assertIn('95.00%', out.getvalue())
        self.assertIn('Cost per valid result: 0.09', out.getvalue())

    def test_cli_zero(self):
        out = io.StringIO()
        with redirect_stdout(out):
            trial_main('--planned 5 --attempts 6 --valid 0 --cost 4'.split())
        self.assertIn('N/A (no valid results)', out.getvalue())

    def test_cli_inconsistent(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ctx:
            trial_main('--planned 2 --attempts 1 --valid 2 --cost 1'.split())
        self.assertEqual(ctx.exception.code, 2)
