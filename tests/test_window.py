import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from ja_proxy_sdk import check_window, window_main


class WindowTests(unittest.TestCase):
    def test_example(self):
        w = check_window(lifetime_s=300, elapsed_s=220, task_s=55, reserve_s=30)
        self.assertEqual((w.remaining_s, w.margin_s, w.fits), (80, -5, False))

    def test_reserve_and_boundary(self):
        for reserve, expected in [(0, True), (24, True), (25, False), (26, False)]:
            self.assertEqual(check_window(lifetime_s=300, elapsed_s=220, task_s=55,
                                          reserve_s=reserve).fits, expected)

    def test_expired(self):
        for elapsed in (60, 65):
            w = check_window(lifetime_s=60, elapsed_s=elapsed, task_s=1)
            self.assertEqual((w.remaining_s, w.margin_s, w.fits), (0, -1, False))

    def test_validation(self):
        for values in [(0, 0, 1, 0), (60, -1, 1, 0), (60, 0, 0, 0), (60, 1, 2, -1),
                       (60, True, 1, 0), (60, 2, 1.5, 0), ('60', 0, 2, 0)]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                check_window(lifetime_s=values[0], elapsed_s=values[1], task_s=values[2], reserve_s=values[3])

    @patch('socket.socket', side_effect=AssertionError('unexpected network'))
    def test_cli(self, _):
        args = '--lifetime-s 300 --task-s 55 --reserve-s 30 --elapsed-s'.split()
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(window_main(args + ['220']), 1)
            self.assertEqual(window_main(args + ['20']), 0)
        self.assertIn('Margin: -5s', out.getvalue())
        self.assertIn('Margin: 195s', out.getvalue())

    def test_cli_invalid(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            window_main('--lifetime-s 0 --task-s 55 --elapsed-s 0'.split())
        self.assertEqual(exc.exception.code, 2)
