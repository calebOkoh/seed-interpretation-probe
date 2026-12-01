"""Week 5 — build owner decisions and seed export.

Handbook Task A: record answers without silently adding requirements; export revised seeds and
public acceptance examples; pilot question-only and counterexample-assisted workflows on the
development cases. Completion criterion: exported seeds contain only confirmed decisions.

The week also replaces the Week 4 hand-written interpretation fixtures with real model output: the
probe generates the alternatives and the Week 4 validator decides which survive.
"""

from pathlib import Path

from sip import trace, workflows
from sip.probe import probe_all

from ..pipeline import Feature

DEV_CASES = ("dev-01", "dev-02", "dev-03", "dev-04")
LOG_PATHS = ("logs/prompt_runs", "logs/llm_cache")


def build_interpretations(context):
    """Code stage: probe every development case, then rebuild the Week 4 traces from the result."""
    client = context.client()
    results = probe_all(DEV_CASES, client, root=context.root)
    trace.main()
    return {"probed": results}


def _pilot(context):
    """Run the pilot once per factory run; later features in the week reuse the same results."""
    if "pilot" not in context.note:
        results = [workflows.run_case(case_id, context.client(), root=context.root)
                   for case_id in DEV_CASES]
        for result in results:
            workflows.write_case_result(result, root=context.root)
        context.note["pilot"] = results
    return context.note["pilot"]


def build_decisions(context):
    """Code stage: run both clarification workflows and collect the reference intent labels."""
    results = _pilot(context)
    return {"cases": [{"case_id": r["case_id"],
                       "question_only_interactions": r["question_only"]["interactions_used"],
                       "counterexample_interactions": r["counterexample"]["interactions_used"],
                       "resolved_reading": r["counterexample"].get("resolved_reading"),
                       "label": r["label"]["intended_reading"]} for r in results]}


def build_exports(context):
    """Code stage: export the revised seeds and acceptance examples for all three conditions."""
    results = _pilot(context)
    findings = [finding for result in results for finding in result["export_findings"]]
    if findings:
        raise ValueError(f"exports carry unconfirmed content: {findings}")
    return {"exports": sum(len(r["exports"]) for r in results), "findings": findings}


def build_pilot_report(context):
    """Code stage: the pilot report comparing the two workflows."""
    results = _pilot(context)
    summary = workflows.summarize(results)
    report = workflows.render_report(results, summary)
    (Path(context.root) / "outputs" / "pilot_report.md").write_text(report)
    return {"summary": summary}


FEATURES = [
    Feature(id="week05-pipeline",
            summary="Declare week 5 in the factory and let it run on an uncommitted working tree",
            paths=("factory/automation.py", "factory/review.py", "factory/weeks/week05.py",
                   "tests/test_week05.py"),
            tests=("tests.test_factory", "tests.test_week05")),
    Feature(id="week05-probe",
            summary="Generate interpretations from seed text with the model instead of fixtures",
            paths=("sip/probe.py", "sip/rules.py", "prompts/shared/probe-system.md",
                   "prompts/shared/probe-interpretations.md", "interpretations",
                   "outputs/traces", "outputs/trace_report.md", "tests/test_week4.py",
                   *LOG_PATHS),
            tests=("tests.test_week4", "tests.test_week05.Probe"),
            build=build_interpretations, needs_live=True),
    Feature(id="week05-owner-decisions",
            summary="Capture intent-owner decisions for both clarification workflows",
            paths=("sip/owner.py", "sip/counterexample.py", "prompts/shared/owner-question.md",
                   "prompts/shared/owner-counterexample.md",
                   "prompts/shared/owner-surrogate-system.md", "owner", *LOG_PATHS),
            tests=("tests.test_week05.OwnerDecisions",),
            build=build_decisions, needs_live=True),
    Feature(id="week05-seed-export",
            summary="Export revised seeds and acceptance examples from confirmed decisions only",
            paths=("sip/export.py", "seeds"),
            tests=("tests.test_week05.SeedExport", "tests.test_week05.CommittedArtifacts"),
            build=build_exports, needs_live=True),
    Feature(id="week05-pilot",
            summary="Pilot both clarification workflows on the development cases",
            paths=("sip/workflows.py", "outputs/pilot", "outputs/pilot_report.md"),
            tests=("tests.test_week05.Pilot",),
            build=build_pilot_report, needs_live=True),
    Feature(id="week05-notes",
            summary="Week 5 note and prompt record",
            paths=("Notes/week05.md", "Notes/README.md", "prompts/week05", "prompts/README.md",
                   "docs/weekly_notes/week05.md"),
            tests=("tests.test_prompts",)),
    Feature(id="week05-presentation",
            summary="Week 5 presentation",
            paths=("presentation",)),
]
