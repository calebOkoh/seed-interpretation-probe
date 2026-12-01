"""Week 5 tests: decision capture, seed export and the pilot.

Completion criterion under test: *exported seeds contain only confirmed decisions*. Every model call
goes through a scripted fake client, so these tests are deterministic and offline.
"""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from sip import export, owner, probe, workflows
from sip.interpretation import validate_interpretation_set
from sip.rules import TEMPLATES

ROOT = Path(__file__).resolve().parent.parent

CASE = {
    "case_id": "t-01", "version": "1.0.0", "split": "development",
    "title": "Overlap",
    "seed_text": "Meeting rooms are booked in time slots. A new booking is rejected if it "
                 "overlaps an existing booking for the same room.",
    "domain": {"resources": ["R1", "R2"], "today": 0},
}

ALTERNATIVES = [
    {"id": "t-01-A", "label": "Touching bookings do not overlap",
     "source_excerpt": "overlaps an existing booking for the same room",
     "rationale": "half-open reading of the quoted phrase",
     "rule": {"template": "interval_overlap",
              "params": {"mode": "half_open", "buffer_min": 0, "scope": "per_resource"}}},
    {"id": "t-01-B", "label": "Touching bookings overlap",
     "source_excerpt": "overlaps an existing booking for the same room",
     "rationale": "closed reading of the quoted phrase",
     "rule": {"template": "interval_overlap",
              "params": {"mode": "closed", "buffer_min": 0, "scope": "per_resource"}}},
]

PUBLIC = [{"state": {"today": 0, "bookings": [{"resource": "R1", "day": 0, "start": 600,
                                               "end": 660, "party": 1}]},
           "request": {"resource": "R1", "day": 0, "start": 630, "end": 690, "party": 1},
           "expected": "reject", "why": "clear overlap"}]


class FakeResponse:
    def __init__(self, digest="fakedigest000001"):
        self.digest = digest

    def provenance(self):
        return {"backend": "fake", "model": "fake-model", "digest": self.digest,
                "request_id": "req_fake", "replayed": False, "cost_usd": 0.0}


class FakeClient:
    """Answers by tag prefix. `answers` maps a prefix to a payload or to callable(prompt)."""

    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def complete_json(self, prompt, *, tag, schema, system=None, max_tokens=None, attempts=2):
        self.calls.append({"tag": tag, "prompt": prompt, "system": system})
        for prefix, answer in self.answers.items():
            if tag.startswith(prefix):
                payload = answer(prompt) if callable(answer) else copy.deepcopy(answer)
                return payload, FakeResponse(f"{abs(hash(tag)) % 10**15:015d}"[:16])
        raise AssertionError(f"no scripted answer for tag {tag}")


def interpretation(alternatives=None):
    return {"case_id": CASE["case_id"], "seed_version": CASE["version"],
            "ambiguity": "Does a booking that starts exactly when another ends overlap it?",
            "proposed_by": "test", "alternatives": copy.deepcopy(alternatives or ALTERNATIVES)}


def labeled():
    alternatives, errors = validate_interpretation_set(CASE, interpretation())
    assert not errors, errors
    return [alt for alt in alternatives if alt["support"] == "supported"]


OWNER_ANSWERS = {
    "owner/question": {"answer": "Back-to-back bookings are fine; the room is never double-booked.",
                       "decided": True, "confidence": "high"},
    "owner/counterexample": {"verdict": "accept", "reasoning": "The room is free at that moment.",
                             "confidence": "high"},
    "owner/label": {"verdict": "accept", "reasoning": "Same ruling on a different booking.",
                    "confidence": "high"},
}


class Probe(unittest.TestCase):
    def test_prompt_carries_the_seed_and_never_the_intended_behavior(self):
        case = probe.load_case("dev-01")
        prompt, provenance = probe.build_prompt(case)
        self.assertIn(case["seed_text"], prompt)
        self.assertIn("interval_overlap", prompt)
        self.assertNotIn("intended_behavior", prompt)
        self.assertNotIn("cases/protected", prompt)
        self.assertEqual(provenance["prompts"][0], "shared/00-shared-instruction")

    def test_model_output_is_validated_not_trusted(self):
        invented = copy.deepcopy(ALTERNATIVES) + [{
            "id": "t-01-C", "label": "Overlap across every room",
            "source_excerpt": "any booking in the building",      # not in the seed
            "rationale": "invented",
            "rule": {"template": "interval_overlap",
                     "params": {"mode": "half_open", "buffer_min": 0, "scope": "global"}}}]
        client = FakeClient({"probe": {"ambiguity": "touching?", "alternatives": invented}})
        _, alternatives, errors = probe.probe_case(CASE, client)
        self.assertEqual(errors, [])
        support = {alt["id"]: alt["support"] for alt in alternatives}
        self.assertEqual(support, {"t-01-A": "supported", "t-01-B": "supported",
                                   "t-01-C": "unsupported"})

    def test_interpretation_records_the_call_that_produced_it(self):
        client = FakeClient({"probe": {"ambiguity": "touching?", "alternatives": ALTERNATIVES}})
        interp, _, _ = probe.probe_case(CASE, client)
        self.assertEqual(interp["provenance"]["backend"], "fake")
        self.assertIn("shared/probe-interpretations", interp["provenance"]["prompts"])
        self.assertEqual(interp["seed_version"], CASE["version"])

    def test_schema_restricts_rules_to_executable_templates(self):
        enum = probe.SCHEMA["properties"]["alternatives"]["items"]["properties"]["rule"][
            "properties"]["template"]["enum"]
        self.assertEqual(sorted(enum), sorted(TEMPLATES), "schema must offer exactly the "
                         "templates the rule interpreter can execute")
        self.assertNotIn("freeform", enum)


class OwnerDecisions(unittest.TestCase):
    def setUp(self):
        self.alternatives = labeled()
        self.client = FakeClient(OWNER_ANSWERS)

    def test_a_verdict_resolves_to_the_reading_that_produced_it(self):
        example = {"state": {"today": 0, "bookings": [{"resource": "R1", "day": 0, "start": 600,
                                                       "end": 660, "party": 1}]},
                   "request": {"resource": "R1", "day": 0, "start": 540, "end": 600, "party": 1}}
        record = owner.ask_counterexample(CASE, tuple(self.alternatives), example, self.client,
                                          tag="owner/counterexample/t-01-0")
        self.assertEqual(record["outcomes"], {"t-01-A": "accept", "t-01-B": "reject"})
        self.assertEqual(record["verdict"], "accept")
        self.assertEqual(record["resolves_to"], "t-01-A")
        self.assertEqual(record["eliminates"], ["t-01-B"])
        self.assertTrue(record["decided"])

    def test_undecided_resolves_nothing(self):
        client = FakeClient({"owner/counterexample": {"verdict": "undecided", "reasoning": "unclear",
                                                      "confidence": "low"}})
        example = {"state": {"today": 0, "bookings": [{"resource": "R1", "day": 0, "start": 600,
                                                       "end": 660, "party": 1}]},
                   "request": {"resource": "R1", "day": 0, "start": 540, "end": 600, "party": 1}}
        record = owner.ask_counterexample(CASE, tuple(self.alternatives), example, client,
                                          tag="owner/counterexample/t-01-0")
        self.assertFalse(record["decided"])
        self.assertIsNone(record["resolves_to"])

    def test_counterexample_workflow_eliminates_one_reading_per_interaction(self):
        record = workflows.run_counterexample(CASE, self.alternatives, self.client)
        self.assertEqual(record["interactions_used"], 1)
        self.assertEqual(record["resolved_reading"], "t-01-A")
        self.assertTrue(record["within_budget"])

    def test_both_workflows_stay_inside_the_shared_budget(self):
        question = workflows.run_question_only(CASE, interpretation(), self.client)
        counterexample = workflows.run_counterexample(CASE, self.alternatives, self.client)
        for record in (question, counterexample):
            self.assertLessEqual(record["interactions_used"], owner.INTERACTION_BUDGET)
            self.assertTrue(record["within_budget"])

    def test_decisions_are_never_marked_confirmed_by_a_human(self):
        record = workflows.run_question_only(CASE, interpretation(), self.client)
        self.assertEqual(record["status"], "surrogate_confirmed")
        self.assertNotEqual(record["status"], "confirmed")
        self.assertEqual(record["owner"], "surrogate")

    def test_the_owner_sees_the_persona_and_no_evaluation_material(self):
        workflows.run_question_only(CASE, interpretation(), self.client)
        call = self.client.calls[0]
        self.assertIn("specification owner", call["system"])
        self.assertIn("surrogate_confirmed", call["system"])
        self.assertNotIn("cases/protected", call["prompt"])
        self.assertNotIn("intended_behavior", call["prompt"])

    def test_the_original_condition_never_consults_the_owner(self):
        record = workflows.run_original(CASE)
        self.assertEqual(record["interactions"], [])
        self.assertEqual(record["interactions_used"], 0)


class SeedExport(unittest.TestCase):
    """The Week 5 completion criterion: exports contain only confirmed decisions."""

    def setUp(self):
        self.alternatives = labeled()
        self.client = FakeClient(OWNER_ANSWERS)
        self.records = {
            "original": workflows.run_original(CASE),
            "question_only": workflows.run_question_only(CASE, interpretation(), self.client),
            "counterexample": workflows.run_counterexample(CASE, self.alternatives, self.client),
        }

    def exported(self, condition):
        return export.export_seed(CASE, self.records[condition], PUBLIC)

    def test_every_export_verifies_against_its_decision_record(self):
        for condition, record in self.records.items():
            self.assertEqual(export.verify_export(self.exported(condition), CASE, record), [],
                             condition)

    def test_original_condition_carries_no_clarification(self):
        exported = self.exported("original")
        self.assertEqual(exported["revised_seed_text"], CASE["seed_text"])
        self.assertEqual(exported["clarifications"], [])
        self.assertEqual(exported["added_chars"], 0)

    def test_revised_seed_begins_with_the_original_text(self):
        for condition in ("question_only", "counterexample"):
            self.assertTrue(self.exported(condition)["revised_seed_text"].startswith(
                CASE["seed_text"]), condition)

    def test_every_clarification_line_traces_to_an_interaction_and_a_call(self):
        exported = self.exported("counterexample")
        record = self.records["counterexample"]
        self.assertEqual(len(exported["clarifications"]), record["interactions_used"])
        for line in exported["clarifications"]:
            interaction = record["interactions"][line["from_interaction"]]
            self.assertEqual(line["call_digest"], interaction["provenance"]["digest"])
            self.assertIn(interaction["verdict"], line["text"])

    def test_an_added_requirement_is_detected(self):
        exported = self.exported("counterexample")
        exported["revised_seed_text"] += "\n- Bookings must also be at least 30 minutes long."
        findings = export.verify_export(exported, CASE, self.records["counterexample"])
        self.assertTrue(any("unlicensed line" in f for f in findings), findings)

    def test_rewriting_a_clarification_is_detected(self):
        exported = self.exported("question_only")
        exported["clarifications"][0]["text"] = "Owner said back-to-back bookings are forbidden."
        findings = export.verify_export(exported, CASE, self.records["question_only"])
        self.assertTrue(any("do not match the decision record" in f for f in findings), findings)

    def test_an_acceptance_example_without_a_ruling_is_detected(self):
        exported = self.exported("counterexample")
        exported["acceptance_examples"].append({
            "source": "owner_decision:9", "expected": "reject",
            "state": {"today": 0, "bookings": []},
            "request": {"resource": "R1", "day": 0, "start": 0, "end": 60, "party": 1}})
        findings = export.verify_export(exported, CASE, self.records["counterexample"])
        self.assertTrue(any("no owner ruling" in f for f in findings), findings)

    def test_only_the_counterexample_condition_ships_executable_acceptance_examples(self):
        question = [x for x in self.exported("question_only")["acceptance_examples"]
                    if x["source"] != "public_example"]
        counterexample = [x for x in self.exported("counterexample")["acceptance_examples"]
                          if x["source"] != "public_example"]
        self.assertEqual(question, [])
        self.assertEqual(len(counterexample), 1)
        self.assertEqual(counterexample[0]["expected"], "accept")

    def test_undecided_answers_add_nothing_to_the_seed(self):
        client = FakeClient({"owner/question": {"answer": "I cannot tell from the spec.",
                                                "decided": False, "confidence": "low"}})
        record = workflows.run_question_only(CASE, interpretation(), client)
        exported = export.export_seed(CASE, record, PUBLIC)
        self.assertEqual(exported["clarifications"], [])
        self.assertEqual(exported["revised_seed_text"], CASE["seed_text"])
        self.assertEqual(exported["unanswered"], 1)

    def test_export_is_written_under_its_condition(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = export.write_export(self.exported("counterexample"), root=tmp)
            self.assertEqual(path.parent.name, "counterexample")
            self.assertEqual(json.loads(path.read_text())["case_id"], "t-01")


def sequenced(verdicts):
    """Owner answers that change from call to call, to model an inconsistent owner."""
    remaining = list(verdicts)

    def answer(_prompt):
        verdict = remaining.pop(0) if remaining else "undecided"
        return {"verdict": verdict, "reasoning": f"ruling: {verdict}", "confidence": "medium"}
    return answer


class Pilot(unittest.TestCase):
    def setUp(self):
        self.alternatives = labeled()
        self.client = FakeClient(OWNER_ANSWERS)

    def test_label_is_the_majority_of_independent_passes(self):
        client = FakeClient({"owner/label": sequenced(["accept", "accept", "reject"])})
        label = workflows.collect_label(CASE, self.alternatives, client, spent=set())
        self.assertEqual(label["protocol"]["passes"], 3)
        self.assertEqual(label["pass_readings"], ["t-01-A", "t-01-A", "t-01-B"])
        self.assertEqual(label["intended_reading"], "t-01-A")
        self.assertEqual(label["agreement"], round(2 / 3, 3))
        self.assertFalse(label["consistent"])

    def test_label_is_withheld_when_no_reading_holds_a_majority(self):
        client = FakeClient({"owner/label": sequenced(["accept", "reject", "undecided"])})
        label = workflows.collect_label(CASE, self.alternatives, client, spent=set())
        self.assertIsNone(label["intended_reading"])
        self.assertIsNone(label["intended_rule"])
        self.assertFalse(label["consistent"])

    def test_a_consistent_owner_is_reported_as_consistent(self):
        client = FakeClient({"owner/label": sequenced(["reject", "reject", "reject"])})
        label = workflows.collect_label(CASE, self.alternatives, client, spent=set())
        self.assertEqual(label["intended_reading"], "t-01-B")
        self.assertEqual(label["agreement"], 1.0)
        self.assertTrue(label["consistent"])

    def test_every_label_pass_uses_a_different_input(self):
        client = FakeClient({"owner/label": sequenced(["accept", "accept", "accept"])})
        label = workflows.collect_label(CASE, self.alternatives, client, spent=set())
        keys = [json.dumps(example, sort_keys=True) for example in label["label_inputs"]]
        self.assertEqual(len(keys), len(set(keys)), "label passes must not reuse an input")

    def test_clarification_inputs_are_held_apart_from_label_inputs(self):
        spent = set()
        counterexample = workflows.run_counterexample(CASE, self.alternatives, self.client,
                                                      spent=spent)
        label = workflows.collect_label(CASE, self.alternatives, self.client, spent=spent)
        shown = workflows._input_keys([i["example"] for i in counterexample["interactions"]])
        labelled = workflows._input_keys(label["label_inputs"])
        self.assertTrue(shown and labelled)
        self.assertEqual(shown & labelled, set(), "a clarification input became a label input")

    def test_no_input_is_spent_twice_even_with_three_readings(self):
        third = {"id": "t-01-C", "label": "Overlap checked across every room",
                 "source_excerpt": "overlaps an existing booking",
                 "rationale": "scope reading",
                 "rule": {"template": "interval_overlap",
                          "params": {"mode": "half_open", "buffer_min": 0, "scope": "global"}}}
        alternatives, errors = validate_interpretation_set(
            CASE, interpretation(ALTERNATIVES + [third]))
        self.assertEqual(errors, [])
        supported = [alt for alt in alternatives if alt["support"] == "supported"]
        self.assertEqual(len(supported), 3)
        client = FakeClient({"owner/counterexample": sequenced(["reject", "reject", "reject"]),
                             "owner/label": sequenced(["reject"] * 9)})
        spent = set()
        counterexample = workflows.run_counterexample(CASE, supported, client, spent=spent)
        label = workflows.collect_label(CASE, supported, client, spent=spent)
        used = [i["example"] for i in counterexample["interactions"]] + label["label_inputs"]
        keys = [json.dumps(example, sort_keys=True) for example in used]
        self.assertGreater(len(keys), 3)
        self.assertEqual(len(keys), len(set(keys)), "an input was put to the owner twice")

    def test_duplicate_acceptance_examples_are_collapsed_and_flagged(self):
        record = workflows.run_counterexample(CASE, self.alternatives, self.client)
        doubled = copy.deepcopy(record)
        doubled["interactions"].append(copy.deepcopy(record["interactions"][0]))
        doubled["interactions_used"] = 2
        exported = export.export_seed(CASE, doubled, PUBLIC)
        sources = [x["source"] for x in exported["acceptance_examples"]]
        self.assertEqual(sources.count("owner_decision:1"), 0, "duplicate input must be collapsed")
        exported["acceptance_examples"].append(exported["acceptance_examples"][-1])
        self.assertIn("acceptance examples contain the same input more than once",
                      export.verify_export(exported, CASE, doubled))

    def test_leakage_check_fires_when_an_input_does_both_jobs(self):
        counterexample = workflows.run_counterexample(CASE, self.alternatives, self.client)
        same = counterexample["interactions"][0]["example"]
        result = {"case_id": "t-01", "counterexample": counterexample,
                  "label": {"label_inputs": [same]}, "exports": {}}
        self.assertTrue(workflows.leakage_findings(result))

    def test_summary_separates_effort_from_added_text(self):
        spent = set()
        records = {"original": workflows.run_original(CASE),
                   "question_only": workflows.run_question_only(CASE, interpretation(), self.client),
                   "counterexample": workflows.run_counterexample(CASE, self.alternatives,
                                                                  self.client, spent=spent)}
        label = workflows.collect_label(CASE, self.alternatives, self.client, spent=spent)
        exports = {condition: export.export_seed(CASE, record, PUBLIC)
                   for condition, record in records.items()}
        result = {"case_id": "t-01", **records, "label": label, "exports": exports,
                  "export_findings": [], "leakage_findings": [],
                  "label_agrees_with_clarification": True}
        summary = workflows.summarize([result])
        self.assertEqual(summary["original"]["owner_interactions"], 0)
        self.assertEqual(summary["question_only"]["owner_interactions"], 1)
        self.assertEqual(summary["counterexample"]["owner_interactions"], 1)
        self.assertEqual(summary["counterexample"]["executable_acceptance_examples"], 1)
        self.assertEqual(summary["question_only"]["executable_acceptance_examples"], 0)
        self.assertEqual(summary["findings"], {"export": [], "leakage": []})
        self.assertGreater(summary["question_only"]["added_chars"], 0)


class CommittedArtifacts(unittest.TestCase):
    """What the factory actually produced this week, checked as committed evidence."""

    def exports(self):
        return [json.loads(path.read_text())
                for path in sorted((ROOT / "seeds").rglob("*.json"))]

    def test_committed_exports_verify_against_their_committed_decisions(self):
        exports = self.exports()
        if not exports:
            self.skipTest("no exports committed yet")
        for exported in exports:
            case = probe.load_case(exported["case_id"])
            if exported["condition"] == "original":
                record = workflows.run_original(case)
            else:
                record = json.loads((ROOT / "owner" / "decisions" /
                                     f"{exported['case_id']}-{exported['condition']}.json").read_text())
            self.assertEqual(export.verify_export(exported, case, record), [],
                             f"{exported['case_id']}/{exported['condition']}")

    def test_committed_labels_are_surrogate_not_confirmed(self):
        labels = list((ROOT / "owner" / "labels").glob("*.json"))
        if not labels:
            self.skipTest("no labels committed yet")
        for path in labels:
            self.assertEqual(json.loads(path.read_text())["status"], "surrogate_confirmed")


if __name__ == "__main__":
    unittest.main()
