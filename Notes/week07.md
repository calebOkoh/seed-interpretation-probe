# Week 7 — Integrate controlled agent builds

**Dates:** Sun Dec 6 – Sat Dec 12, 2026 · Phase: Complete (Week 7 of 13)
**Branch:** `fresh/week7` (based on `fresh/week6`)

## Requirements (P1 13 Week Plan, Week 7)

1. Add fresh contexts and fixed build limits.
2. Keep owner interactions in the clarification stage.
3. Verify that all three seed conditions receive identical public development feedback.

## Completion criterion

"Same runner and budgets work for all conditions."

## Work done

| # | Item | Evidence | Commit |
|---|---|---|---|
| 1 | Controlled runner: fresh context, fixed budget, resettable workspace, evidence capture | `sip/runner.py`, `tests/test_runner.py` | `e1f1b61` |
| 2 | Missing-controls audit and the 24-build development run | `docs/week07/missing_controls.md`, `artifacts/week07/runner_development_run.json` | `2f7e454` |
| 3 | Runner exposed through the single entry point (`start.py --run`, version 0.7.0) | `start.py` | `4714289` |

## Verification (Task B)

```
$ python3 start.py --run
builds 24 · build_limit 3
identical_budgets            : true
identical_public_feedback    : true
all_contexts_fresh           : true
all_workspaces_reset         : true
owner_interaction_during_build: false
failures_retained            : 12
success_by_condition         : original 8, question_only 6, counterexample 6
simulated_agent              : true

$ python3 -m unittest discover -s tests -t .
Ran 28 tests in 0.407s
OK
```

**Completion criterion — MET.** 24 builds (4 development cases x 3 conditions x 2 starts)
ran through one `run_build` function with one `BUILD_LIMIT` of 3 attempts. Condition affects
exactly one thing — which seed text is handed to the agent — and nothing else.

- **Fresh contexts.** A new `Context` per build; `carried` is empty in all 24 records.
- **Fixed build limits.** `build_limit: 3` recorded in every record; no build exceeded it.
- **Resettable workspace.** Each build runs in its own temp directory, destroyed on exit;
  a test writes a file into a workspace and asserts the directory is gone afterwards.
- **Owner interaction confined to clarification.** `Context.ask_owner` raises
  `OwnerInteractionError`; no build recorded an interaction.
- **Identical public feedback.** `public_feedback(case, artifact)` does not accept the
  condition as an argument, so feedback cannot differ between arms; a test asserts the
  parameter is absent, and the run reports `identical_public_feedback: true`.
- **Evidence capture.** 12 failures retained across the run, each with the failing checks.

## Honest reading of the success counts

`original 8 / question_only 6 / counterexample 6` is **not a finding**. The adapter is a
deterministic offline stand-in whose guessing rule happens to match the unclarified default
on these four cases. Every record carries `simulated_agent: true`, and the runner prints the
caveat on every run. The number becomes meaningful only when a real coding agent is wired in.

## Missing controls

Six, recorded in `docs/week07/missing_controls.md`: real coding agent; wall-clock and token
caps; randomized condition order (Week 9); protected-test scoring; real owner decisions;
per-build usage records. None of them concern condition fairness, which is the criterion
this week.

## Open items

Unchanged: six `owner_pending` facts, question limit of 3, DEV-01 / FINAL-02 overlap,
instructor confirmation. Deferred by instruction: D2 package, protocol, demo.

## Next actions

Week 8 (`fresh/week8`): fix only development-discovered defects, freeze prompts, examples,
owner protocol, runner and analysis plan, run a clean installation check, stop adding
features.
