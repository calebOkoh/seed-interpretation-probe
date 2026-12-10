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
| 3 | Runner exposed through the single entry point (`start.py --run`) | `start.py` | `4714289` |
| 4 | Live coding-agent adapter: real API calls, logged, sandboxed execution | `sip/agent.py` | see below |
| 5 | Live controlled builds with public/hidden check split | `sip/live.py`, `artifacts/week07/live_run.json` | see below |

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

## Live coding agent (gap closed)

The offline stand-in was replaced by a real coding agent: `sip/agent.py` sends the seed to
`claude-haiku-5-5`, asks for a `decide(booking) -> str` implementation, executes the
returned code against the public checks, and feeds failures back on the next attempt within
the same 3-attempt budget. Every call is logged to `logs/prompt_runs/` with its
`request_id`, usage and latency.

Scoring is split so the comparison is honest: the four grid inputs on which both
interpretations AGREE are the public development feedback, identical for all conditions and
safe to show; the one input on which they DIFFER is withheld and used only to score whether
the generated code matches the owner's confirmed intent.

```
$ python3 start.py --live
builds 12 · model claude-haiku-5-5 · build_limit 3
identical_budgets true · identical_public_feedback true
all_contexts_fresh true · all_workspaces_reset true
public_pass_by_condition   : original 4, question_only 4, counterexample 4
intent_match_by_condition  : original 2, question_only 3, counterexample 3
scored_builds_by_condition : original 3, question_only 3, counterexample 3
failures_retained 4 · usage 4,349 in / 10,063 out · 53.8 s
```

Per build:

```
DEV-01 all three conditions  intended=free   got=free    match=True
DEV-02 all three conditions  intended=reject got=reject  match=True
DEV-03 all three conditions  unscored (owner abstained)
DEV-04 original       attempts=2  intended=false got=true   match=False
DEV-04 question_only  attempts=2  intended=false got=false  match=True
DEV-04 counterexample attempts=3  intended=false got=false  match=True
```

**What this is and is not.** It is evidence that the runner drives a real agent fairly and
that the clarified seeds change generated behavior on at least one case (DEV-04, where the
unclarified seed produced the wrong boundary behavior and both clarified seeds produced the
right one). It is **not** a result: four development cases, one start each, simulated owner
answers, and three of twelve builds unscored because the owner abstained on DEV-03. The
final comparison is Week 9 on the eight sealed specifications.

## Honest reading of the offline success counts

`original 8 / question_only 6 / counterexample 6` is **not a finding**. The adapter is a
deterministic offline stand-in whose guessing rule happens to match the unclarified default
on these four cases. Every record carries `simulated_agent: true`, and the runner prints the
caveat on every run. The number becomes meaningful only when a real coding agent is wired in.

## Missing controls

Five remain, recorded in `docs/week07/missing_controls.md`. The real coding agent is now
**closed** (see above), and per-build usage records are captured for live builds. Still
open: wall-clock and token caps; randomized condition order (Week 9); protected-test
scoring; real owner decisions. None of them concern condition fairness, which is the criterion
this week.

## Open items

Unchanged: six `owner_pending` facts, question limit of 3, DEV-01 / FINAL-02 overlap,
instructor confirmation. Deferred by instruction: D2 package, protocol, demo.

## Next actions

Week 8 (`fresh/week8`): fix only development-discovered defects, freeze prompts, examples,
owner protocol, runner and analysis plan, run a clean installation check, stop adding
features.
