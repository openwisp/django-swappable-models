"""Check the repository's CI and focused test entry point."""

import contextlib
import io
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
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
        label = "tests.test_swapper.SwapperTestCase.test_fields"
        with patch("openwisp_utils.test.runner.validate_test_labels") as validate:
            runner = runpy.run_path("runtests")
            with patch.object(sys, "argv", ["runtests", label]), patch(
                "unittest.main"
            ) as run:
                run.return_value.result.wasSuccessful.return_value = True
                self.assertEqual(runner["main"](), 0)
        validate.assert_called_once()
        run.assert_called_once_with(module=None, argv=["runtests", label], exit=False)

    def test_rejects_non_test_command(self):
        runner = runpy.run_path("runtests")
        with patch.object(sys, "argv", ["runtests", "--help"]):
            with patch("subprocess.run") as run, contextlib.redirect_stderr(
                io.StringIO()
            ):
                self.assertEqual(runner["main"](), 2)
                run.assert_not_called()

    def test_rejects_a_non_test_callable_without_executing_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copy2("runtests", root / "runtests")
            tests = root / "tests"
            tests.mkdir()
            (tests / "__init__.py").write_text("")
            (tests / "test_unsafe.py").write_text(
                "from pathlib import Path\n"
                "def NotATest():\n"
                "    Path('executed').touch()\n"
            )
            result = subprocess.run(
                [sys.executable, str(root / "runtests"), "tests.test_unsafe.NotATest"],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse((root / "executed").exists())

    def test_full_entrypoint_also_runs_runner_regressions(self):
        with patch.object(sys, "argv", ["runtests"]):
            with patch("subprocess.run") as run:
                run.return_value.returncode = 0
                with self.assertRaises(SystemExit) as result:
                    runpy.run_path("runtests", run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(
            run.call_args_list[0].args[0],
            [sys.executable, "-m", "unittest", "test_runner.py"],
        )
        self.assertEqual(run.call_args_list[1].args[0], ["tox"])

    def test_runner_regressions_can_run_without_tox(self):
        with patch.object(sys, "argv", ["runtests", "test_runner.py"]):
            with patch("subprocess.run") as run:
                run.return_value.returncode = 0
                with self.assertRaises(SystemExit) as result:
                    runpy.run_path("runtests", run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        run.assert_called_once()

    def test_failing_runner_regressions_stop_tox(self):
        with patch.object(sys, "argv", ["runtests"]):
            with patch("subprocess.run") as run:
                run.return_value.returncode = 1
                with self.assertRaises(SystemExit) as result:
                    runpy.run_path("runtests", run_name="__main__")
        self.assertEqual(result.exception.code, 1)
        run.assert_called_once()
