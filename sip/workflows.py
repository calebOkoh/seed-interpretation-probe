"""The two clarification workflows and the Week 5 pilot that runs both on the development cases.

`question_only` is the D1 baseline: one ordinary clarification question per ambiguity, answered in
prose. `counterexample` is the treatment: the owner rules on a concrete input on which two readings
disagree, which eliminates one reading per interaction. Both use the same owner persona and the same
three-interaction budget, so the conditions differ only in what the owner is shown.

Inputs are spent deliberately. The simplest distinguishing input goes to the owner during
clarification; the next one is held back to collect the reference intent label, which the protected
tests are written from. No input does both jobs, so a counterexample-condition seed never contains a
future test input.
"""

import json
from collections import Counter
from pathlib import Path

from . import owner
from .counterexample import distinguishing_examples
from .export import export_seed, verify_export, write_export
from .interpretation import validate_interpretation_set
from .probe import load_case

ROOT = Path(__file__).resolve().parent.parent
LABEL_REPEATS = 3        # independent reference-intent passes per case
SEARCH_LIMIT = 12        # distinguishing inputs to generate per pair before spending them


def supported_alternatives(case, interpretation):
    labeled, errors = validate_interpretation_set(case, interpretation)
    return [alt for alt in labeled if alt["support"] == "supported"], labeled, errors


def _pairs_to_resolve(alternatives, budget):
    """Successive pairs an elimination protocol would put to the owner, capped by the budget."""
    return [(alternatives[0], alternatives[index]) for index in range(1, len(alternatives))][:budget]


def _input_key(example):
    return json.dumps({"state": example["state"], "request": example["request"]}, sort_keys=True)


def _spend(case, alt_a, alt_b, spent):
    """The simplest distinguishing input for this pair that no earlier interaction has used.

    One input is never asked about twice, in either condition or in a label pass. Reusing one would
    double-count an acceptance example and would let the same booking be ruled on under two
    different pairs, which the pilot showed can produce contradictory verdicts.
    """
    for example in distinguishing_examples(case, alt_a, alt_b, limit=SEARCH_LIMIT):
        key = _input_key(example)
        if key not in spent:
            spent.add(key)
            return example
    return None


def run_original(case):
    """The control condition: the owner is never consulted."""
    return owner.decision_record(case, "original", [])


def run_question_only(case, interpretation, client, *, budget=owner.INTERACTION_BUDGET):
    """Baseline: ask the ambiguity as an ordinary clarification question, no example shown."""
    interactions = [owner.ask_question(case, interpretation["ambiguity"], client,
                                       tag=f"owner/question/{case['case_id']}-0")][:budget]
    return owner.decision_record(case, "question_only", interactions)


def run_counterexample(case, alternatives, client, *, budget=owner.INTERACTION_BUDGET, spent=None):
    """Treatment: rule on concrete inputs, one reading eliminated per interaction."""
    spent = set() if spent is None else spent
    interactions, survivors = [], list(alternatives)
    while len(survivors) > 1 and len(interactions) < budget:
        alt_a, alt_b = survivors[0], survivors[1]
        example = _spend(case, alt_a, alt_b, spent)
        if example is None:
            break
        record = owner.ask_counterexample(case, (alt_a, alt_b), example, client,
                                          tag=f"owner/counterexample/{case['case_id']}-{len(interactions)}")
        interactions.append(record)
        if not record["decided"] or record["resolves_to"] is None:
            break
        survivors = [alt for alt in survivors if alt["id"] not in record["eliminates"]]
    chosen = survivors[0]["id"] if len(survivors) == 1 else None
    record = owner.decision_record(case, "counterexample", interactions)
    record["resolved_reading"] = chosen
    return record


def _one_label_pass(case, alternatives, client, *, spent, budget, index):
    """One reference-intent pass over held-out inputs. Returns (reading, verdicts, inputs)."""
    survivors, verdicts, used_inputs = list(alternatives), [], []
    while len(survivors) > 1 and len(verdicts) < budget:
        alt_a, alt_b = survivors[0], survivors[1]
        example = _spend(case, alt_a, alt_b, spent)
        if example is None:
            break
        record = owner.ask_counterexample(
            case, (alt_a, alt_b), example, client,
            tag=f"owner/label/{case['case_id']}-r{index}-{len(verdicts)}")
        verdicts.append(record)
        used_inputs.append(example)
        if record["resolves_to"] is None:
            break
        survivors = [alt for alt in survivors if alt["id"] not in record["eliminates"]]
    reading = survivors[0]["id"] if len(survivors) == 1 else None
    return reading, verdicts, used_inputs


def collect_label(case, alternatives, client, *, spent=None, budget=owner.INTERACTION_BUDGET,
                  repeats=LABEL_REPEATS):
    """Reference intent label: `repeats` independent passes on disjoint held-out inputs.

    The Week 5 pilot found the owner's ruling is not invariant to which input it is shown, so a
    single pass is not a safe label. Each pass uses different inputs and the label is the strict
    majority reading; without one the case is left unlabeled and the disagreement is reported.
    """
    spent = set() if spent is None else spent
    readings, verdicts, used_inputs = [], [], []
    for index in range(repeats):
        reading, pass_verdicts, pass_inputs = _one_label_pass(
            case, alternatives, client, spent=spent, budget=budget, index=index)
        if not pass_verdicts:
            break
        readings.append(reading)
        verdicts += pass_verdicts
        used_inputs += pass_inputs

    counts = Counter(reading for reading in readings if reading)
    top, votes = counts.most_common(1)[0] if counts else (None, 0)
    majority = top if votes * 2 > len(readings) else None
    chosen = next((alt for alt in alternatives if alt["id"] == majority), None)
    return {"case_id": case["case_id"], "seed_version": case["version"], "status": owner.STATUS,
            "confirmed_by": "intent-owner surrogate (frozen persona)",
            "protocol": {"passes": len(readings), "requested_repeats": repeats,
                         "rule": "strict majority of independent passes on disjoint inputs"},
            "pass_readings": readings, "agreement": round(votes / len(readings), 3) if readings else None,
            "consistent": len(counts) == 1 and None not in readings,
            "intended_reading": majority,
            "intended_rule": chosen["rule"] if chosen else None,
            "label_inputs": used_inputs,
            "verdicts": [{"pair": v["pair"], "example": v["example"], "verdict": v["verdict"],
                          "reasoning": v["reasoning"], "confidence": v["confidence"],
                          "provenance": v["provenance"]} for v in verdicts]}


def _input_keys(examples):
    return {_input_key(example) for example in examples}


def leakage_findings(case_result):
    """Did anything the agent will see carry information reserved for evaluation?"""
    findings = []
    shown = _input_keys([i["example"] for i in case_result["counterexample"]["interactions"]
                         if i["form"] == "counterexample"])
    labelled = _input_keys(case_result["label"]["label_inputs"])
    overlap = shown & labelled
    if overlap:
        findings.append(f"{case_result['case_id']}: {len(overlap)} input(s) used both to clarify "
                        "and to label reference intent")
    for condition, export in case_result["exports"].items():
        if "intended" in json.dumps(export).lower() and condition != "label":
            findings.append(f"{case_result['case_id']}/{condition}: export mentions intended behavior")
    return findings


def run_case(case_id, client, *, root=ROOT):
    """Probe output in, both workflows and the reference label out, for one development case."""
    case = load_case(case_id, root=root)
    interpretation = json.loads((Path(root) / "interpretations" / f"{case_id}.json").read_text())
    alternatives, labeled, errors = supported_alternatives(case, interpretation)
    if errors:
        raise ValueError(f"{case_id}: interpretation set invalid: {errors}")
    public = json.loads((Path(root) / "cases" / "public_examples" / f"{case_id}.json").read_text())

    spent = set()
    records = {"original": run_original(case),
               "question_only": run_question_only(case, interpretation, client),
               "counterexample": run_counterexample(case, alternatives, client, spent=spent)}
    label = collect_label(case, alternatives, client, spent=spent)

    exports, export_findings = {}, []
    for condition, record in records.items():
        export = export_seed(case, record, public["examples"])
        export_findings += [f"{case_id}/{condition}: {finding}"
                            for finding in verify_export(export, case, record)]
        write_export(export, root=root)
        exports[condition] = export

    result = {"case_id": case_id, "seed_version": case["version"],
              "ambiguity": interpretation["ambiguity"],
              "alternatives": {"total": len(labeled), "supported": len(alternatives)},
              "pairs_offered": len(_pairs_to_resolve(alternatives, owner.INTERACTION_BUDGET)),
              **records, "label": label, "exports": exports,
              "export_findings": export_findings}
    result["leakage_findings"] = leakage_findings(result)
    result["label_agrees_with_clarification"] = (
        records["counterexample"].get("resolved_reading") == label["intended_reading"]
        if label["intended_reading"] else None)
    return result


def write_case_result(result, *, root=ROOT):
    owner.write_json({k: v for k, v in result.items() if k != "exports"},
                     Path(root) / "outputs" / "pilot" / f"{result['case_id']}.json")
    owner.write_json(result["label"], Path(root) / "owner" / "labels" / f"{result['case_id']}.json")
    for condition in ("question_only", "counterexample"):
        owner.write_json(result[condition],
                         Path(root) / "owner" / "decisions" / f"{result['case_id']}-{condition}.json")


def summarize(results):
    """Per-condition pilot totals: effort, added facts, unanswered questions, resolution."""
    summary = {}
    for condition in ("original", "question_only", "counterexample"):
        records = [result[condition] for result in results]
        exports = [result["exports"][condition] for result in results]
        summary[condition] = {
            "cases": len(records),
            "owner_interactions": sum(r["interactions_used"] for r in records),
            "within_budget": all(r["within_budget"] for r in records),
            "unanswered": sum(len(r["unanswered"]) for r in records),
            "clarifications_added": sum(len(e["clarifications"]) for e in exports),
            "added_chars": sum(e["added_chars"] for e in exports),
            "executable_acceptance_examples": sum(
                sum(1 for x in e["acceptance_examples"] if x["source"] != "public_example")
                for e in exports),
            "ambiguity_resolved_to_one_reading": sum(
                1 for r in records if r.get("resolved_reading")),
        }
    summary["reference_labels"] = {
        "cases_labeled": sum(1 for r in results if r["label"]["intended_reading"]),
        "cases_unlabeled_no_majority": sum(1 for r in results
                                           if not r["label"]["intended_reading"]),
        "owner_consistent_across_inputs": sum(1 for r in results if r["label"]["consistent"]),
        "mean_agreement": round(sum(r["label"]["agreement"] or 0 for r in results) / len(results), 3)
        if results else None,
        "label_agrees_with_clarification": sum(1 for r in results
                                               if r["label_agrees_with_clarification"] is True),
    }
    summary["findings"] = {"export": [f for r in results for f in r["export_findings"]],
                           "leakage": [f for r in results for f in r["leakage_findings"]]}
    return summary


def render_report(results, summary):
    """The Week 5 pilot report: what each workflow cost and what it actually added to the seed."""
    lines = ["# Week 5 pilot — question-only vs counterexample-assisted clarification", "",
             f"Development cases: {', '.join(r['case_id'] for r in results)}. "
             f"Owner: surrogate (frozen persona), budget {len(results) and 3} interactions per case "
             "per condition.", "",
             "## Per condition", "",
             "| Condition | Owner interactions | Unanswered | Clarifications added | Chars added "
             "| Executable acceptance examples | Ambiguity resolved |",
             "|---|---|---|---|---|---|---|"]
    for condition in ("original", "question_only", "counterexample"):
        row = summary[condition]
        lines.append(f"| {condition} | {row['owner_interactions']} | {row['unanswered']} | "
                     f"{row['clarifications_added']} | {row['added_chars']} | "
                     f"{row['executable_acceptance_examples']} | "
                     f"{row['ambiguity_resolved_to_one_reading']}/{row['cases']} |")
    lines += ["", "## Per case", ""]
    for result in results:
        counterexample = result["counterexample"]
        question = result["question_only"]
        lines += [f"### {result['case_id']} (seed v{result['seed_version']})", "",
                  f"- **Ambiguity:** {result['ambiguity']}",
                  f"- **Supported readings:** {result['alternatives']['supported']} of "
                  f"{result['alternatives']['total']} proposed",
                  f"- **Question-only:** {question['interactions_used']} interaction(s); "
                  f"owner answered: \"{question['interactions'][0]['answer']}\""
                  if question["interactions"] else "- **Question-only:** no interaction",
                  f"- **Counterexample:** {counterexample['interactions_used']} interaction(s); "
                  f"resolved to {counterexample.get('resolved_reading') or 'no single reading'}"]
        for interaction in counterexample["interactions"]:
            lines.append(f"  - {owner.render_example(interaction['example'])} "
                         f"{interaction['pair'][0]} would {interaction['outcomes'][interaction['pair'][0]]}, "
                         f"{interaction['pair'][1]} would {interaction['outcomes'][interaction['pair'][1]]}; "
                         f"owner ruled **{interaction['verdict']}** ({interaction['confidence']} confidence)")
        label = result["label"]
        lines += [f"- **Reference label:** intended reading "
                  f"{label['intended_reading'] or 'undetermined (no majority)'} from "
                  f"{label['protocol']['passes']} independent pass(es) on disjoint inputs "
                  f"{label['pass_readings']}, agreement {label['agreement']}; agrees with the "
                  f"clarification outcome: {result['label_agrees_with_clarification']}",
                  f"- **Added chars:** question-only "
                  f"{result['exports']['question_only']['added_chars']}, counterexample "
                  f"{result['exports']['counterexample']['added_chars']}", ""]
    labels = summary["reference_labels"]
    lines += ["## Reference intent labels", "",
              f"- Cases with a majority reading: {labels['cases_labeled']} of "
              f"{len(results)}; unlabeled for want of a majority: "
              f"{labels['cases_unlabeled_no_majority']}.",
              f"- Owner gave the same reading on every input in "
              f"{labels['owner_consistent_across_inputs']} of {len(results)} cases; mean agreement "
              f"{labels['mean_agreement']}.",
              f"- The majority label matched the counterexample workflow's outcome in "
              f"{labels['label_agrees_with_clarification']} of {len(results)} cases.",
              "- Where the owner is not invariant to the input it is shown, the label is a majority "
              "of passes rather than a single ruling, and the disagreement is carried into the "
              "limitations rather than averaged away.", ""]
    findings = summary["findings"]
    lines += ["## Fairness, leakage and export checks", "",
              f"- Export checks (only confirmed decisions exported): "
              f"{'no findings' if not findings['export'] else findings['export']}",
              f"- Leakage checks (clarification inputs disjoint from label inputs): "
              f"{'no findings' if not findings['leakage'] else findings['leakage']}",
              f"- Both clarification conditions stayed within the "
              f"{3}-interaction budget: "
              f"{summary['question_only']['within_budget'] and summary['counterexample']['within_budget']}",
              "- Both conditions were answered by the same owner persona, which is what keeps the "
              "assistance equal; the conditions differ only in whether a concrete input was shown.",
              ""]
    return "\n".join(lines)
