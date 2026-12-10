"""Unit tests for env_check.py.

Run with: python3 -m unittest discover -s tests -t .
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from unittest import mock

import env_check


def _git(*args: str, cwd: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class TestPythonVersionCheck(unittest.TestCase):
    def test_passes_on_recent_python(self):
        with mock.patch.object(env_check.sys, "version_info", (3, 12, 0)):
            check = env_check.check_python_version()
        self.assertTrue(check.passed)

    def test_fails_on_old_python(self):
        with mock.patch.object(env_check.sys, "version_info", (3, 9, 0)):
            check = env_check.check_python_version()
        self.assertFalse(check.passed)


class TestGitRepoCheck(unittest.TestCase):
    def test_passes_inside_git_work_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            _git("init", "-q", cwd=tmp)
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_git_repo()
        self.assertTrue(check.passed, check.detail)

    def test_fails_outside_git_work_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_git_repo()
        self.assertFalse(check.passed)

    def test_fails_when_git_missing_from_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(env_check.shutil, "which", return_value=None):
                with mock.patch.object(env_check, "ROOT", tmp):
                    check = env_check.check_git_repo()
        self.assertFalse(check.passed)
        self.assertIn("not found", check.detail)


class TestGitBranchCheck(unittest.TestCase):
    def test_reports_branch_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            _git("init", "-q", "-b", "main", cwd=tmp)
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_git_branch()
        self.assertTrue(check.passed)
        self.assertIn("main", check.detail)

    def test_fails_outside_git_work_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_git_branch()
        self.assertFalse(check.passed)


class TestEnvFileCheck(unittest.TestCase):
    def test_fails_when_env_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            _git("init", "-q", cwd=tmp)
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_env_file()
        self.assertFalse(check.passed)

    def test_fails_when_env_exists_but_not_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            _git("init", "-q", cwd=tmp)
            with open(os.path.join(tmp, ".env"), "w") as fh:
                fh.write("SOME_KEY=not-a-real-secret\n")
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_env_file()
        self.assertFalse(check.passed)

    def test_passes_when_env_exists_and_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            _git("init", "-q", cwd=tmp)
            with open(os.path.join(tmp, ".gitignore"), "w") as fh:
                fh.write(".env\n")
            with open(os.path.join(tmp, ".env"), "w") as fh:
                fh.write("SOME_KEY=not-a-real-secret\n")
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_env_file()
        self.assertTrue(check.passed, check.detail)
        # The check must never surface the file's contents.
        self.assertNotIn("not-a-real-secret", check.detail)


class TestLogsDirCheck(unittest.TestCase):
    def test_creates_missing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_logs_dir()
            self.assertTrue(check.passed)
            self.assertTrue(os.path.isdir(os.path.join(tmp, "logs", "prompt_runs")))

    def test_passes_when_directory_already_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "logs", "prompt_runs"))
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_logs_dir()
        self.assertTrue(check.passed)


class TestStdlibOnlyCheck(unittest.TestCase):
    def test_passes_with_only_stdlib_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "a.py"), "w") as fh:
                fh.write("import os\nimport json\nfrom collections import OrderedDict\n")
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_stdlib_only()
        self.assertTrue(check.passed, check.detail)

    def test_passes_with_local_module_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "helper.py"), "w") as fh:
                fh.write("import os\n")
            with open(os.path.join(tmp, "main.py"), "w") as fh:
                fh.write("import helper\n")
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_stdlib_only()
        self.assertTrue(check.passed, check.detail)

    def test_fails_on_third_party_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "bad.py"), "w") as fh:
                fh.write("import definitely_not_a_stdlib_or_local_module\n")
            with mock.patch.object(env_check, "ROOT", tmp):
                check = env_check.check_stdlib_only()
        self.assertFalse(check.passed)
        self.assertIn("definitely_not_a_stdlib_or_local_module", check.detail)


class TestRunChecks(unittest.TestCase):
    def test_returns_all_expected_checks(self):
        checks = env_check.run_checks()
        names = [c.name for c in checks]
        self.assertEqual(
            names,
            [
                "python_version",
                "git_repo",
                "git_branch",
                "env_file",
                "logs_prompt_runs_dir",
                "stdlib_only",
            ],
        )
        for c in checks:
            self.assertIsInstance(c.passed, bool)
            self.assertIsInstance(c.detail, str)


class TestMainJsonOutput(unittest.TestCase):
    def test_json_flag_emits_valid_json_list(self):
        import contextlib
        import io
        import json

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            env_check.main(["--json"])
        payload = json.loads(buf.getvalue())
        self.assertIsInstance(payload, list)
        self.assertEqual(len(payload), 6)
        for entry in payload:
            self.assertIn("name", entry)
            self.assertIn("passed", entry)
            self.assertIn("detail", entry)


if __name__ == "__main__":
    unittest.main()
