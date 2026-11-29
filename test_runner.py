"""Check the repository's CI and focused test entry point."""

import contextlib
import io
import runpy
import sys
import unittest
from unittest.mock import patch


class TestEntrypoint(unittest.TestCase):
    def test_full_suite_runs_tox(self):
        runner = runpy.run_path("runtests")
        with patch.object(sys, "argv", ["runtests"]):
            with patch("subprocess.run") as run:
                run.return_value.returncode = 0
                self.assertEqual(runner["main"](), 0)
        self.assertEqual(run.call_args.args[0], ["tox"])

    def test_focused_selection_runs_unittest(self):
        runner = runpy.run_path("runtests")
        label = "tests.test_swapper.SwapperTestCase.test_fields"
        with patch.object(sys, "argv", ["runtests", label]):
            with patch("subprocess.run") as run:
                run.return_value.returncode = 0
                self.assertEqual(runner["main"](), 0)
        self.assertEqual(
            run.call_args.args[0], [sys.executable, "-m", "unittest", label]
        )

    def test_rejects_non_test_command(self):
        runner = runpy.run_path("runtests")
        with patch.object(sys, "argv", ["runtests", "--help"]):
            with patch("subprocess.run") as run, contextlib.redirect_stderr(
                io.StringIO()
            ):
                self.assertEqual(runner["main"](), 2)
                run.assert_not_called()
