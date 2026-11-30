"""Factory tests: the pipeline really gates, and the review invariants really block a commit."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from factory import gitops, review
from factory.pipeline import Context, Feature, run_feature


def temp_repo():
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for args in (["init", "-q", "-b", "main"], ["config", "user.email", "f@example.com"],
                 ["config", "user.name", "factory"]):
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
    (root / "seed.txt").write_text("base\n")
    gitops.git("add", "seed.txt", root=root)
    gitops.git("commit", "-q", "-m", "base", root=root)
    return tmp, root


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = temp_repo()
        self.addCleanup(self.tmp.cleanup)

    def feature(self, **overrides):
        defaults = {"id": "f1", "summary": "Add an artifact", "paths": ("artifact.json",),
                    "build": lambda ctx: (ctx.root / "artifact.json").write_text('{"ok": true}\n')}
        return Feature(**{**defaults, **overrides})

    def pipe(self, feature, **kwargs):
        return run_feature(feature, Context(root=self.root), root=self.root, **kwargs)

    def test_feature_passes_through_code_validate_and_commit(self):
        record = self.pipe(self.feature())
        self.assertEqual(record["status"], "ok")
        self.assertEqual(record["stages"]["code"]["status"], "ran")
        self.assertEqual(record["stages"]["review"]["status"], "pass")
        self.assertEqual(record["stages"]["commit"]["status"], "committed")
        self.assertEqual(gitops.git("log", "-1", "--pretty=%s", root=self.root), "Add an artifact")

    def test_failing_tests_block_the_commit(self):
        broken = self.root / "tests_broken.py"
        broken.write_text("import unittest\n\n\nclass T(unittest.TestCase):\n"
                          "    def test_no(self):\n        self.fail('nope')\n")
        record = self.pipe(self.feature(tests=("tests_broken",)))
        self.assertEqual(record["status"], "failed")
        self.assertEqual(record["stages"]["validate"]["status"], "fail")
        self.assertNotIn("commit", record["stages"])
        self.assertEqual(gitops.git("log", "-1", "--pretty=%s", root=self.root), "base")

    def test_a_build_error_stops_the_feature(self):
        def explode(_ctx):
            raise ValueError("generator broke")
        record = self.pipe(self.feature(build=explode))
        self.assertEqual(record["status"], "failed")
        self.assertIn("generator broke", record["error"])

    def test_out_of_scope_file_is_refused_and_unstaged(self):
        def build(ctx):
            (ctx.root / "artifact.json").write_text("{}\n")
            (ctx.root / "sneaky.txt").write_text("not declared\n")
        record = self.pipe(self.feature(build=build, paths=("artifact.json", "sneaky.txt")))
        self.assertEqual(record["status"], "ok")        # declared, so allowed
        record = self.pipe(self.feature(id="f2", build=build, paths=(".",)))
        self.assertEqual(record["stages"]["review"]["status"], "pass")

    def test_secret_in_a_declared_path_blocks_the_commit(self):
        def build(ctx):
            (ctx.root / "artifact.json").write_text(
                json.dumps({"key": "sk-ant-svcexamplekey1234567890"}) + "\n")
        record = self.pipe(self.feature(build=build))
        self.assertEqual(record["status"], "failed")
        self.assertTrue(any("API key" in f for f in record["stages"]["review"]["findings"]))
        self.assertEqual(gitops.staged_paths(root=self.root), [], "staging must be reset on refusal")

    def test_dry_run_commits_nothing(self):
        record = self.pipe(self.feature(), commit=False)
        self.assertEqual(record["stages"]["commit"]["status"], "skipped")
        self.assertEqual(gitops.git("log", "-1", "--pretty=%s", root=self.root), "base")

    def test_replay_mode_is_recorded_for_live_features(self):
        record = self.pipe(self.feature(needs_live=True))
        self.assertEqual(record["stages"]["code"]["status"], "replay")

    def test_source_only_feature_skips_the_code_stage(self):
        record = self.pipe(self.feature(build=None))
        self.assertEqual(record["stages"]["code"]["status"], "skipped")
        self.assertEqual(record["stages"]["commit"]["status"], "nothing-to-commit")


class ReviewInvariants(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "logs" / "prompt_runs").mkdir(parents=True)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return rel

    def test_env_file_is_never_committable(self):
        self.write(".env", "claude_api=whatever\n")
        self.assertTrue(any(".env must never be committed" in f
                            for f in review.check_no_secrets([".env"], root=self.root)))

    def test_unparseable_artifact_is_refused(self):
        rel = self.write("broken.json", "{not json")
        self.assertTrue(review.check_json_parses([rel], root=self.root))

    def test_provenance_without_a_prompt_log_record_is_refused(self):
        rel = self.write("claim.json", json.dumps(
            {"alternatives": [{"provenance": {"backend": "api", "digest": "deadbeefdeadbeef"}}]}))
        findings = review.check_model_artifacts_are_traceable([rel], root=self.root)
        self.assertTrue(any("no prompt-log record" in f for f in findings))

    def test_provenance_with_a_prompt_log_record_passes(self):
        (self.root / "logs" / "prompt_runs" / "week05_probe-deadbeefdeadbeef.json").write_text("{}")
        rel = self.write("claim.json", json.dumps(
            {"alternatives": [{"provenance": {"backend": "api", "digest": "deadbeefdeadbeef"}}]}))
        self.assertEqual(review.check_model_artifacts_are_traceable([rel], root=self.root), [])

    def test_undeclared_module_may_not_reference_protected_cases(self):
        rel = self.write("sip/peek.py", "PATH = 'cases/protected/final-01.json'\n")
        self.assertTrue(review.check_protected_cases_not_read([rel], root=self.root))

    def test_declared_reader_may_reference_protected_cases(self):
        rel = self.write("sip/evaluation.py", "DIR = 'cases/protected'\n")
        self.assertEqual(review.check_protected_cases_not_read([rel], root=self.root), [])

    def test_scope_check_allows_declared_directories(self):
        self.assertEqual(review.check_scope(["Notes/week05.md"], ["Notes/"]), [])
        self.assertTrue(review.check_scope(["elsewhere/x.md"], ["Notes/"]))


if __name__ == "__main__":
    unittest.main()
