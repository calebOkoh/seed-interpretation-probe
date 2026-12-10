"""Seed Interpretation Probe — single entry point.

Standard library only, offline by default.

    python3 start.py --status     environment and case-set status
    python3 start.py --pilot      run both clarification workflows, write artifacts
    python3 start.py --examples   write one valid and one rejected counterexample artifact
    python3 start.py --run        controlled agent builds across all three conditions (offline)
    python3 start.py --live       controlled builds against the real coding agent (costs credit)
    python3 start.py --all        all of the above
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "artifacts" / "week06"
VERSION = "0.8.0"


def status() -> int:
    from sip.interpret import development_cases
    dev = development_cases()
    pub = sorted((ROOT / "cases" / "final" / "public").glob("FINAL-*.json"))
    print(f"seed-interpretation-probe {VERSION}")
    print(f"python            : {sys.version.split()[0]}")
    print(f"development cases : {len(dev)} ({', '.join(c['id'] for c in dev)})")
    print(f"final public cases: {len(pub)}")
    print(f"protected set     : sealed, not read by this tool")
    return subprocess.run([sys.executable, "tools/cases_manifest.py"], cwd=ROOT).returncode


def view(selection: str = "all") -> int:
    """Seed, question, counterexample, decision and build results, per case."""
    from sip.view import render
    print(render(selection))
    return 0


def examples() -> int:
    """One valid counterexample and one rejected example, as committed artifacts."""
    from sip.counterexample import Counterexample, generate
    from sip.interpret import interpret_case, load_case

    valid_case = load_case(ROOT / "cases" / "development" / "DEV-01.json")
    reject_case = load_case(ROOT / "cases" / "development" / "REJECT-01.json")

    a, b = interpret_case(valid_case)[0]
    valid = generate(a, b)
    ra, rb = interpret_case(reject_case)[0]
    rejected = generate(ra, rb)

    assert isinstance(valid, Counterexample), "DEV-01 must yield a valid counterexample"
    assert not isinstance(rejected, Counterexample), "REJECT-01 must be rejected"

    OUT.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tool_version": VERSION,
        "valid_example": valid.to_dict(),
        "rejected_example": rejected.to_dict(),
    }
    (OUT / "examples.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"valid    : {valid.case_id} {valid.input_description} -> a={valid.result_a} b={valid.result_b}")
    print(f"rejected : {rejected.case_id} reason={rejected.reason}")
    print(f"artifact -> {(OUT / 'examples.json').relative_to(ROOT)}")
    return 0


def run() -> int:
    """Controlled agent builds across all three conditions."""
    from sip.runner import development_run
    summary = development_run()
    out = ROOT / "artifacts" / "week07"
    out.mkdir(parents=True, exist_ok=True)
    (out / "runner_development_run.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                     encoding="utf-8")
    headline = {k: summary[k] for k in (
        "builds", "build_limit", "identical_budgets", "identical_public_feedback",
        "all_contexts_fresh", "all_workspaces_reset", "owner_interaction_during_build",
        "failures_retained", "success_by_condition", "simulated_agent")}
    print(json.dumps(headline, indent=2))
    print("NOTE: the agent adapter is a deterministic offline stand-in; per-condition "
          "success counts are not research findings.")
    print(f"artifact -> {(out / 'runner_development_run.json').relative_to(ROOT)}")
    return 0 if summary["identical_budgets"] and summary["identical_public_feedback"] else 1


def live() -> int:
    """Controlled builds against the REAL coding agent. Costs API credit."""
    from sip.live import live_run
    summary = live_run(starts=1)
    out = ROOT / "artifacts" / "week07"
    out.mkdir(parents=True, exist_ok=True)
    (out / "live_run.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    headline = {k: summary[k] for k in (
        "builds", "model", "identical_budgets", "identical_public_feedback",
        "all_contexts_fresh", "all_workspaces_reset", "public_pass_by_condition",
        "intent_match_by_condition", "scored_builds_by_condition", "failures_retained",
        "usage", "latency_seconds")}
    print(json.dumps(headline, indent=2))
    print(f"artifact -> {(out / 'live_run.json').relative_to(ROOT)}")
    return 0 if summary["identical_budgets"] and summary["identical_public_feedback"] else 1


def pilot() -> int:
    from sip.pilot import main as pilot_main
    return pilot_main()


def findings() -> int:
    """Preliminary cost and clarification findings. Pilot results, not final results."""
    pilot_path = ROOT / "artifacts" / "week05" / "pilot_records.json"
    timing = sorted((ROOT / "logs" / "timing").glob("*_timing.json"))
    data = json.loads(pilot_path.read_text(encoding="utf-8"))["summary"]
    t = json.loads(timing[-1].read_text(encoding="utf-8")) if timing else {}
    report = {
        "status": "PRELIMINARY — pilot results on 4 development cases with simulated owner "
                  "answers. Not final results.",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tool_version": VERSION,
        "clarification_findings": {
            "by_condition": data["by_condition"],
            "added_facts_identical_across_workflows": data["added_facts_identical_across_workflows"],
            "unanswered_questions": data["unanswered_questions"],
            "unequal_assistance": data["unequal_assistance"],
            "exports_contain_only_confirmed_decisions": data["exports_containing_only_confirmed_decisions"],
        },
        "cost_findings": {
            "clarification_stage_model_calls": 0,
            "note": "The clarification stage runs offline: interpretations execute "
                    "deterministic rules, so the pilot consumed no API credit.",
            "measured_median_latency_seconds": t.get("median_seconds"),
            "projected_48_build_calls": t.get("extrapolation", {}).get("total_model_calls"),
            "projected_48_build_serial_minutes": t.get("extrapolation", {}).get("estimated_serial_minutes"),
        },
        "not_yet_measured": [
            "behavioral success on the eight final specifications (Week 9)",
            "coding-agent build time and cost (Week 7 runner)",
            "real owner decisions; all pilot answers are simulated",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "preliminary_findings.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--view", nargs="?", const="all", default=None, metavar="CASE",
                    help="seed, question, counterexample and build results (e.g. --view DEV-01)")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--examples", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--live", action="store_true", help="real coding agent; costs API credit")
    ap.add_argument("--findings", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    if args.view is not None and not (args.all or args.status or args.examples
                                      or args.pilot or args.run or args.live or args.findings):
        return view(args.view)
    if not any(v for k, v in vars(args).items() if k != "view"):
        ap.print_help()
        return 0
    rc = 0
    if args.all or args.view is not None:
        print("\n=== view ===")
        rc |= view(args.view or "all")
    for flag, fn in (("status", status), ("examples", examples), ("pilot", pilot), ("run", run), ("live", live), ("findings", findings)):
        if (args.all and flag != "live") or getattr(args, flag):
            print(f"\n=== {flag} ===")
            rc |= fn()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
