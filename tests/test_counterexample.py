"""Validation tests for the counterexample generator (Week 4).

Completion criterion under test: "Tests detect invalid or nondistinguishing examples."
"""

import unittest
from dataclasses import replace

from sip import rules
from sip.counterexample import (
    IDENTICAL_INTERPRETATIONS,
    MISMATCHED_PAIR,
    NONDISTINGUISHING,
    UNSUPPORTED_EXCERPT,
    Counterexample,
    Rejection,
    generate,
)
from sip.interpret import development_cases, interpret_case, interpretations_for


def first_pair(case):
    return interpret_case(case)[0]


class TestRules(unittest.TestCase):
    def test_notice_threshold_differs_only_at_the_boundary(self):
        inside = rules.NoticeInput(threshold_hours=24, minutes_before_start=2880)
        boundary = rules.NoticeInput(threshold_hours=24, minutes_before_start=1440)
        late = rules.NoticeInput(threshold_hours=24, minutes_before_start=60)
        for inp in (inside, late):
            self.assertEqual(
                rules.notice_threshold(inp, boundary_inclusive=True),
                rules.notice_threshold(inp, boundary_inclusive=False),
            )
        self.assertEqual(rules.notice_threshold(boundary, boundary_inclusive=True), rules.FREE)
        self.assertEqual(rules.notice_threshold(boundary, boundary_inclusive=False), rules.FEE)

    def test_capacity_counts_the_new_request_or_not(self):
        at_limit = rules.CapacityInput(limit=3, existing_overlapping=3)
        self.assertEqual(rules.capacity_admits(at_limit, new_request_counts=True), rules.REJECT)
        self.assertEqual(rules.capacity_admits(at_limit, new_request_counts=False), rules.ACCEPT)

    def test_occupancy_end_day(self):
        inp = rules.OccupancyInput(start_day=1, end_day=3, counted_day=3)
        self.assertTrue(rules.day_occupied(inp, end_day_counts=True))
        self.assertFalse(rules.day_occupied(inp, end_day_counts=False))

    def test_unknown_dimension_is_an_error(self):
        with self.assertRaises(ValueError):
            rules.input_grid("colour")


class TestGeneratorProducesCounterexamples(unittest.TestCase):
    def test_every_development_case_yields_a_distinguishing_example(self):
        cases = development_cases()
        self.assertEqual(len(cases), 4, "expected the fixed four development cases")
        for case in cases:
            for a, b in interpret_case(case):
                result = generate(a, b)
                self.assertIsInstance(result, Counterexample, f"{case['id']} produced {result}")
                self.assertTrue(result.distinguishing)
                self.assertNotEqual(result.result_a, result.result_b)

    def test_trace_runs_from_seed_excerpt_to_differing_outputs(self):
        a, b = first_pair(development_cases()[0])
        result = generate(a, b)
        self.assertIn("seed excerpt:", result.trace[0])
        self.assertTrue(result.trace[-1].startswith("differs on:"))
        self.assertIn(result.excerpt.lower(), development_cases()[0]["seed"].lower())


class TestGeneratorRejectsInvalidExamples(unittest.TestCase):
    """The completion criterion: invalid or nondistinguishing examples are detected."""

    def setUp(self):
        self.a, self.b = first_pair(development_cases()[0])

    def test_rejects_nondistinguishing_alternatives(self):
        """Two readings that bind the rule identically never differ -> rejected."""
        twin = replace(self.b, knob_value=self.a.knob_value)
        result = generate(self.a, twin)
        self.assertIsInstance(result, Rejection)
        self.assertEqual(result.reason, IDENTICAL_INTERPRETATIONS)

    def test_rejects_when_rule_outputs_agree_on_every_grid_input(self):
        """A rule whose knob has no behavioral effect is reported nondistinguishing."""
        original = rules.RULE_FAMILIES["interval"]
        rules.RULE_FAMILIES["interval"] = (
            "inert_rule",
            lambda inp, boundary_inclusive: rules.FREE,
            "boundary_inclusive",
        )
        try:
            result = generate(self.a, self.b)
        finally:
            rules.RULE_FAMILIES["interval"] = original
        self.assertIsInstance(result, Rejection)
        self.assertEqual(result.reason, NONDISTINGUISHING)

    def test_rejects_excerpt_not_present_in_the_seed(self):
        unsupported_a = replace(self.a, excerpt="within seven business days", supported=False)
        unsupported_b = replace(self.b, excerpt="within seven business days", supported=False)
        result = generate(unsupported_a, unsupported_b)
        self.assertIsInstance(result, Rejection)
        self.assertEqual(result.reason, UNSUPPORTED_EXCERPT)

    def test_rejects_pair_describing_different_ambiguities(self):
        other = replace(self.b, ambiguity_id="A9")
        result = generate(self.a, other)
        self.assertIsInstance(result, Rejection)
        self.assertEqual(result.reason, MISMATCHED_PAIR)


class TestExcerptSupport(unittest.TestCase):
    def test_unsupported_alternative_is_labelled_not_dropped(self):
        case = dict(development_cases()[0])
        case["seed"] = "An unrelated sentence with none of the original wording."
        a, b = interpretations_for(case, case["ambiguities"][0])
        self.assertFalse(a.supported)
        self.assertFalse(b.supported)
        self.assertEqual(a.excerpt, case["ambiguities"][0]["excerpt"])


if __name__ == "__main__":
    unittest.main()


class TestKnobInference(unittest.TestCase):
    """Week 6: readings that say the same thing must bind the same knob."""

    def test_inclusive_and_exclusive_cues(self):
        from sip.interpret import infer_knob
        self.assertTrue(infer_knob("The threshold is closed: exactly 24 hours still counts."))
        self.assertFalse(infer_knob("The threshold is open: strictly more than 24 hours."))
        self.assertIsNone(infer_knob("The intended behavior is whatever the owner decides."))

    def test_equivalent_readings_are_rejected_as_identical(self):
        from sip.counterexample import IDENTICAL_INTERPRETATIONS, Rejection, generate
        from sip.interpret import interpret_case, load_case
        from pathlib import Path
        case = load_case(Path("cases/development/REJECT-01.json"))
        a, b = interpret_case(case)[0]
        result = generate(a, b)
        self.assertIsInstance(result, Rejection)
        self.assertEqual(result.reason, IDENTICAL_INTERPRETATIONS)
