"""Integration tests for the controlled runner (Week 7).

Completion criterion under test: "Same runner and budgets work for all conditions."
"""

import unittest

from sip.runner import (
    BUILD_LIMIT,
    CONDITIONS,
    Context,
    OfflineAgentAdapter,
    OwnerInteractionError,
    Workspace,
    development_run,
    public_feedback,
    run_build,
    seed_for,
)
from sip.interpret import development_cases, interpret_case


class TestConditionFairness(unittest.TestCase):
    def setUp(self):
        self.summary = development_run()

    def test_every_condition_runs_on_the_same_runner_with_the_same_budget(self):
        self.assertEqual(self.summary["builds"], 24)  # 4 cases x 3 conditions x 2 starts
        self.assertTrue(self.summary["identical_budgets"])
        for record in self.summary["records"]:
            self.assertEqual(record["build_limit"], BUILD_LIMIT)

    def test_public_development_feedback_is_identical_across_conditions(self):
        self.assertTrue(self.summary["identical_public_feedback"])

    def test_feedback_cannot_depend_on_condition(self):
        """public_feedback does not take the condition as an argument."""
        case = development_cases()[0]
        artifact = {"knob_value": True}
        self.assertEqual(public_feedback(case, artifact), public_feedback(case, artifact))
        self.assertNotIn("condition", public_feedback.__code__.co_varnames)

    def test_each_condition_gets_the_same_number_of_builds(self):
        counts = {c: sum(1 for r in self.summary["records"] if r["condition"] == c)
                  for c in CONDITIONS}
        self.assertEqual(len(set(counts.values())), 1, counts)


class TestResetAndFreshContext(unittest.TestCase):
    def test_workspace_is_destroyed_after_a_build(self):
        with Workspace() as ws:
            path = ws.path
            (path / "scratch.txt").write_text("state from a previous build")
            self.assertTrue(path.exists())
        self.assertFalse(path.exists())

    def test_every_build_gets_a_fresh_context(self):
        summary = development_run()
        self.assertTrue(summary["all_contexts_fresh"])
        self.assertTrue(summary["all_workspaces_reset"])

    def test_contexts_do_not_share_state(self):
        a = Context("DEV-01", "original", 1, "seed")
        a.carried["leaked"] = True
        b = Context("DEV-01", "original", 2, "seed")
        self.assertEqual(b.carried, {})


class TestOwnerInteractionConfinedToClarification(unittest.TestCase):
    def test_build_time_owner_interaction_is_refused(self):
        ctx = Context("DEV-01", "counterexample", 1, "seed")
        with self.assertRaises(OwnerInteractionError):
            ctx.ask_owner("may I ask one more question?")

    def test_no_build_recorded_an_owner_interaction(self):
        self.assertFalse(development_run()["owner_interaction_during_build"])


class TestEvidenceCapture(unittest.TestCase):
    def test_failures_are_retained_not_discarded(self):
        summary = development_run()
        self.assertGreater(summary["failures_retained"], 0)
        for record in summary["records"]:
            if not record["succeeded"]:
                self.assertTrue(record["failures"], f"{record['case_id']} lost its failures")

    def test_build_limit_is_never_exceeded(self):
        for record in development_run()["records"]:
            self.assertLessEqual(record["attempts_used"], BUILD_LIMIT)

    def test_seed_digest_recorded_for_every_build(self):
        for record in development_run()["records"]:
            self.assertEqual(len(record["seed_digest"]), 16)


class TestSeedSelection(unittest.TestCase):
    def test_original_condition_receives_the_unmodified_seed(self):
        case = development_cases()[0]
        self.assertEqual(seed_for(case, "original"), case["seed"])

    def test_clarified_conditions_receive_the_exported_revised_seed(self):
        case = development_cases()[0]
        for condition in ("question_only", "counterexample"):
            self.assertTrue(seed_for(case, condition).startswith(case["seed"]))

    def test_adapter_is_marked_simulated(self):
        self.assertTrue(OfflineAgentAdapter.simulated)
        record = run_build(development_cases()[0], "original",
                           development_cases()[0]["seed"], 1)
        self.assertTrue(record["simulated_agent"])


if __name__ == "__main__":
    unittest.main()
