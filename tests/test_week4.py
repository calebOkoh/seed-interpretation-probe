"""Week 4 validation tests: detect invalid and nondistinguishing counterexamples. Run: python -m unittest -v"""

import copy
import json
import unittest
from pathlib import Path

from sip.counterexample import check_counterexample, generate_all
from sip.interpretation import validate_interpretation_set
from sip.rules import decide

ROOT = Path(__file__).resolve().parent.parent
DEV = ["dev-01", "dev-02", "dev-03", "dev-04"]


def load(cid):
    case = json.loads((ROOT / "cases" / "development" / f"{cid}.json").read_text())
    interp = json.loads((ROOT / "interpretations" / f"{cid}.json").read_text())
    return case, interp


def alts(cid):
    case, interp = load(cid)
    labeled, errors = validate_interpretation_set(case, interp)
    assert not errors, errors
    return case, {a["id"]: a for a in labeled}


def bk(resource, start, end, party=1, day=0, **kw):
    return {"resource": resource, "day": day, "start": start, "end": end, "party": party, **kw}


class RuleInterpreter(unittest.TestCase):
    def test_half_open_vs_closed_adjacency(self):
        state = {"today": 0, "bookings": [bk("R1", 600, 660)]}
        req = bk("R1", 660, 720)
        self.assertEqual(decide({"template": "interval_overlap", "params": {"mode": "half_open", "buffer_min": 0, "scope": "per_resource"}}, state, req), "accept")
        self.assertEqual(decide({"template": "interval_overlap", "params": {"mode": "closed", "buffer_min": 0, "scope": "per_resource"}}, state, req), "reject")

    def test_capacity_concurrent_vs_daily(self):
        state = {"today": 0, "bookings": [bk("HALL", 540, 600, 30), bk("HALL", 840, 900, 30)]}
        req = bk("HALL", 720, 780, 20)
        p = {"limit": 50, "comparison": "le"}
        self.assertEqual(decide({"template": "capacity", "params": {**p, "aggregation": "peak_concurrent"}}, state, req), "accept")
        self.assertEqual(decide({"template": "capacity", "params": {**p, "aggregation": "daily_total"}}, state, req), "reject")

    def test_bad_params_raise(self):
        with self.assertRaises(ValueError):
            decide({"template": "capacity", "params": {"limit": 50}}, {"today": 0, "bookings": []}, bk("HALL", 0, 60))


class InterpretationSchema(unittest.TestCase):
    def test_unsupported_alternatives_labeled(self):
        # Since Week 5 the alternatives are model-generated, so this asserts the labeling
        # mechanism on an injected alternative rather than on a fixture that may not recur.
        case, interp = load("dev-01")
        interp = copy.deepcopy(interp)
        interp["alternatives"].append({
            "id": "dev-01-X", "label": "Overlap checked across every room",
            "source_excerpt": "rejected if it overlaps any booking in the building",
            "rule": {"template": "interval_overlap",
                     "params": {"mode": "half_open", "buffer_min": 0, "scope": "global"}}})
        labeled, errors = validate_interpretation_set(case, interp)
        self.assertEqual(errors, [])
        injected = {alt["id"]: alt for alt in labeled}["dev-01-X"]
        self.assertEqual(injected["support"], "unsupported")
        self.assertIn("source excerpt not found in seed text", injected["support_reasons"])

    def test_every_supported_excerpt_is_in_seed(self):
        for cid in DEV:
            case, a = alts(cid)
            for alt in a.values():
                if alt["support"] == "supported":
                    self.assertIn(alt["source_excerpt"].lower(), case["seed_text"].lower())

    def test_bad_rule_marks_unsupported(self):
        case, interp = load("dev-01")
        interp = copy.deepcopy(interp)
        interp["alternatives"][0]["rule"]["params"]["mode"] = "fuzzy"
        labeled, _ = validate_interpretation_set(case, interp)
        self.assertEqual(labeled[0]["support"], "unsupported")

    def test_version_mismatch_and_single_alternative_are_errors(self):
        case, interp = load("dev-03")
        interp = copy.deepcopy(interp)
        interp["seed_version"] = "0.9.0"
        interp["alternatives"] = interp["alternatives"][:1]
        _, errors = validate_interpretation_set(case, interp)
        self.assertTrue(any("seed_version" in e for e in errors))
        self.assertTrue(any("fewer than two" in e for e in errors))


class CounterexampleValidation(unittest.TestCase):
    def test_generator_finds_distinguishing_input_for_every_supported_pair(self):
        for cid in DEV:
            case, a = alts(cid)
            for result in generate_all(case, list(a.values())):
                self.assertIsNotNone(result["example"], f"{cid} {result['pair']}")
                x, y = (a[i] for i in result["pair"])
                self.assertTrue(check_counterexample(case, x, y, result["example"])["valid"])
                self.assertNotEqual(*result["outputs"].values())

    def test_unsupported_alternatives_never_get_counterexamples(self):
        for cid in DEV:
            case, a = alts(cid)
            used = {i for r in generate_all(case, list(a.values())) for i in r["pair"]}
            self.assertFalse(used & {k for k, v in a.items() if v["support"] == "unsupported"})

    def test_nondistinguishing_example_rejected(self):
        case, a = alts("dev-01")
        clear_overlap = {"state": {"today": 0, "bookings": [bk("R1", 600, 660)]}, "request": bk("R1", 630, 690)}
        v = check_counterexample(case, a["dev-01-A"], a["dev-01-B"], clear_overlap)
        self.assertFalse(v["valid"])
        self.assertEqual(v["reason"], "nondistinguishing")

    def test_public_examples_are_nondistinguishing(self):
        # Public examples must not leak the ambiguity: every supported alternative agrees on them.
        for cid in DEV:
            case, a = alts(cid)
            sup = [x for x in a.values() if x["support"] == "supported"]
            for ex in json.loads((ROOT / "cases" / "public_examples" / f"{cid}.json").read_text())["examples"]:
                outs = {decide(x["rule"], ex["state"], ex["request"]) for x in sup}
                self.assertEqual(outs, {ex["expected"]}, cid)

    def test_invalid_examples_rejected(self):
        case, a = alts("dev-01")
        A, B = a["dev-01-A"], a["dev-01-B"]
        base = {"state": {"today": 0, "bookings": [bk("R1", 600, 660)]}, "request": bk("R1", 540, 600)}
        self.assertTrue(check_counterexample(case, A, B, base)["valid"])
        broken = {
            "unknown resource": {"request": bk("R9", 540, 600)},
            "end not after start": {"request": bk("R1", 600, 540)},
            "time outside": {"request": bk("R1", 540, 1500)},
            "party must be": {"request": bk("R1", 540, 600, party=0)},
            "in the past": {"request": bk("R1", 540, 600, day=-1)},
        }
        for needle, patch in broken.items():
            ex = {**copy.deepcopy(base), **patch}
            v = check_counterexample(case, A, B, ex)
            self.assertFalse(v["valid"], needle)
            self.assertEqual(v["reason"], "invalid")
            self.assertTrue(any(needle in p for p in v["problems"]), (needle, v["problems"]))

    def test_mutating_valid_counterexample_to_agreement_is_caught(self):
        case, a = alts("dev-03")
        r = generate_all(case, list(a.values()))[0]
        ex = copy.deepcopy(r["example"])
        ex["request"]["resource"] = ex["state"]["bookings"][0]["resource"]  # same room: both alternatives now reject
        self.assertEqual(check_counterexample(case, a["dev-03-A"], a["dev-03-B"], ex)["reason"], "nondistinguishing")


if __name__ == "__main__":
    unittest.main()
