# Missing-controls list (Week 7)

Audit of the controlled runner (`sip/runner.py`) for condition fairness, reset behavior,
resource caps and evidence capture (P1-07A). Controls that are **in place** are listed with
the evidence that proves them; controls that are **missing** are listed with what they
block.

## In place

| Control | Mechanism | Evidence |
|---|---|---|
| Condition fairness — same runner | One `run_build` for all three conditions; condition only selects the seed text | `tests/test_runner.py::test_every_condition_runs_on_the_same_runner_with_the_same_budget` |
| Condition fairness — same budget | `BUILD_LIMIT = 3` attempts, recorded in every build record | `identical_budgets: true` |
| Condition fairness — same feedback | `public_feedback(case, artifact)` does not take the condition as an argument | `identical_public_feedback: true`; `test_feedback_cannot_depend_on_condition` |
| Equal build counts | 2 starts per condition per case | `test_each_condition_gets_the_same_number_of_builds` |
| Fresh context | A new `Context` per build; `carried` always empty | `all_contexts_fresh: true` |
| Workspace reset | Per-build temp directory, destroyed on exit | `test_workspace_is_destroyed_after_a_build` |
| Owner interaction confined to clarification | `Context.ask_owner` raises `OwnerInteractionError` | `test_build_time_owner_interaction_is_refused` |
| Evidence capture | Failures retained per attempt; seed digest per build | `failures_retained: 12`; `test_failures_are_retained_not_discarded` |
| Protected-set isolation | The runner reads `cases/development/` and `artifacts/week05/` only | no reference to `cases/final/protected/` in `sip/` |

## Missing

| # | Missing control | Consequence | Needed by |
|---|---|---|---|
| 1 | ~~**Real coding agent.**~~ **CLOSED.** `sip/agent.py` drives `claude-haiku-5-5`: the seed goes out, generated `decide` code comes back, is executed against the public checks and retried within the same budget. 12 live builds recorded in `artifacts/week07/live_run.json`. The offline stand-in remains available for free, deterministic runs. | — | closed |
| 2 | **Wall-clock and token caps.** `BUILD_LIMIT` caps attempts, not time or tokens. A live agent could exceed budget inside one attempt. | Unequal resource use between conditions would be invisible. | before any live run |
| 3 | **Randomized condition order.** Builds currently run in a fixed condition order. The plan requires randomized order with the seed recorded (Week 9). | Order effects confounded with condition. | Week 9 |
| 4 | **Protected-test scoring.** The runner scores against public checks only; final scoring by the protected set is not wired. | No behavioral-success metric yet. | Week 9 |
| 5 | **Real owner decisions.** Clarified seeds come from the Week 5 pilot, whose answers are simulated. | Clarified conditions carry stand-in content. | owner rulings |
| 6 | ~~**Per-build usage records.**~~ **CLOSED** for live builds: tokens, latency and `request_id` are captured per attempt in `logs/prompt_runs/` and aggregated in the run summary. | — | closed |

## Verdict

The completion criterion — "Same runner and budgets work for all conditions" — is met: one
runner, one budget, one feedback function, verified across 24 builds. Everything in the
missing list concerns realism and final scoring, not condition fairness.
