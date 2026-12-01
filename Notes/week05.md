# Week 5 — Build owner decisions and seed export

Plan dates: Sun Nov 22 – Sat Nov 28, 2026 (Prototype phase, week 5 of 13). Executed 2026-11-30.
Branch `week-05`. No package submitted this week; D2 is Week 6.

## Requirements

Handbook Task A, in order:
1. Record answers without silently adding requirements.
2. Export revised seeds and public acceptance examples.
3. Pilot question-only and counterexample-assisted workflows on the development cases.

Deliverables: decision-capture and seed-export code; exported revised seeds and acceptance examples
containing only confirmed decisions; pilot records for both workflows, with added facts compared
across workflows and any unequal assistance, unanswered questions or leakage identified.

Carried into this week from the brief: the Week 4 interpretations were hand-written fixtures. The
probing mechanism now has to call the model for real.

## Completion criteria

| Criterion | Source |
|---|---|
| **Exported seeds contain only confirmed decisions** | Handbook Week 5 completion criterion |
| Both workflows run on all four development cases under one owner and one budget | Task A step 3 |
| Added facts, unequal assistance, unanswered questions and leakage are each reported | P1-05A |
| The probe's alternatives come from a model call, not a fixture | Project brief |

## Work done

| Component | Path | Role |
|---|---|---|
| Probe | `sip/probe.py` | Sends the seed text to the model, gets ambiguity + alternatives back, runs them through the Week 4 validator |
| Decision capture | `sip/owner.py` | Two interaction forms, one shared budget, one persona; records every answer with the call that produced it |
| Seed export | `sip/export.py` | Revised seeds and acceptance examples, plus `verify_export` which re-derives them from the record |
| Workflows and pilot | `sip/workflows.py` | The two conditions, the reference-label protocol, leakage checks and the pilot summary |
| Tests | `tests/test_week05.py` | 32 tests across `Probe`, `OwnerDecisions`, `SeedExport`, `Pilot`, `CommittedArtifacts` |
| Prompts as run | `prompts/week05/`, `prompts/shared/` | P1-05A and P1-05B resolved; probe and owner templates |
| Artifacts | `interpretations/`, `owner/`, `seeds/`, `outputs/pilot/`, `outputs/pilot_report.md` | |

### How a decision becomes a seed, and why nothing else can
The clarification text in an exported seed is a **pure function of the decision record** —
`export.clarification_line` reads only that interaction's own fields, and no model call is involved.
`verify_export` re-derives the whole revised seed from the record and reports any line that is not
licensed by a decision. That is what makes the completion criterion checkable instead of asserted;
`SeedExport.test_an_added_requirement_is_detected` and `test_rewriting_a_clarification_is_detected`
show it catching both failure modes.

### Pilot result (4 development cases, surrogate owner, budget 3)

| Condition | Owner interactions | Unanswered | Clarifications added | Chars added | Executable acceptance examples | Ambiguity resolved to one reading |
|---|---|---|---|---|---|---|
| original | 0 | 0 | 0 | 0 | 0 | 0/4 |
| question_only | 4 | 0 | 4 | 1823 | 0 | 0/4 |
| counterexample | 5 | 0 | 5 | 2240 | 5 | 4/4 |

Evidence: `outputs/pilot_report.md`, `outputs/pilot/dev-0N.json`.

Reading of this, stated carefully: both workflows cost about the same owner effort (4 vs 5
interactions, both inside budget) and add about the same amount of text (1823 vs 2240 characters).
The difference is in kind, not volume — the counterexample workflow ends with a ruling on a concrete
input, which resolves the ambiguity to exactly one executable reading in 4 of 4 cases and ships 5
executable acceptance examples; the question-only workflow ends with prose, which resolves to no
executable reading and ships none. Whether that difference changes what an agent *builds* is the
Week 7–9 question, not something this pilot answers.

## Discovered defect: the owner is not invariant to the input it is shown

The first pilot run took the reference intent label from a single held-out ruling. Comparing that
label with the same owner's prose answer and with its ruling on other inputs showed the owner
changing its mind: a single ruling is not a safe label.

Fix applied in this week, before anything was frozen: `collect_label` now runs three independent
passes on **disjoint** held-out inputs and takes the strict majority; without a majority the case is
left unlabeled. Measured outcome (`owner/labels/*.json`):

| Case | Pass readings | Majority label | Agreement | Consistent |
|---|---|---|---|---|
| dev-01 | A, A, A | dev-01-A | 1.00 | yes |
| dev-02 | A, B, B | dev-02-B | 0.67 | no |
| dev-03 | B, A, B | dev-03-B | 0.67 | no |
| dev-04 | B, B, A | dev-04-B | 0.67 | no |

So the owner was internally consistent in 1 of 4 cases, mean agreement 0.75, and the majority label
matched the counterexample workflow's outcome in 3 of 4 cases (dev-03 is the mismatch). This is the most important
finding of the week and it cuts against the tool: it means the reference labels this study will
score against are themselves noisy, and part of any observed difference between conditions could be
owner instability rather than clarification quality. It is recorded here, in the pilot report, and
must appear in D2's remaining-work and in D3's limitations.

Two further defects, both found in this week's own evidence and both fixed before the final run:

- The counterexample generator's advance-window grid was too narrow to supply three disjoint
  held-out inputs for dev-04, which left that case unlabeled. The grid was widened
  (`sip/counterexample.py`).
- Inputs were being picked per pair, so a case with three readings could put the **same booking** to
  the owner twice. On dev-04 that produced two near-duplicate clarification lines and two identical
  acceptance examples, inflating the counterexample condition's headline count. Worse, in one
  superseded label pass the owner gave *contradictory verdicts on the same booking* depending on
  which pair of readings was named it — `reject` under (A,B), `accept` under (B,C)
  (`logs/prompt_runs/` digests `a6d19d934adedd8d` and `80121a4dfa14f5b6`, retained as superseded
  evidence). Every input is now single-use across the whole case (`workflows._spend`), duplicate
  acceptance examples are collapsed at the source, and `verify_export` reports a repeated input as a
  finding. `Pilot.test_no_input_is_spent_twice_even_with_three_readings` covers the three-reading
  case the earlier test could not reach.

## Verification

Criterion: **exported seeds contain only confirmed decisions.**

| Check | Evidence | Result |
|---|---|---|
| Every export re-derives from its decision record | `SeedExport.test_every_export_verifies_against_its_decision_record` | pass |
| Committed exports verify against committed decisions | `CommittedArtifacts.test_committed_exports_verify_against_their_committed_decisions` (12 exports) | pass |
| An injected extra requirement is caught | `test_an_added_requirement_is_detected` | pass |
| A rewritten clarification is caught | `test_rewriting_a_clarification_is_detected` | pass |
| An acceptance example with no ruling is caught | `test_an_acceptance_example_without_a_ruling_is_detected` | pass |
| Undecided answers add nothing to the seed | `test_undecided_answers_add_nothing_to_the_seed` | pass |
| `original` condition carries no clarification | `test_original_condition_carries_no_clarification` | pass |
| A repeated acceptance input is caught | `test_duplicate_acceptance_examples_are_collapsed_and_flagged` | pass |
| Pipeline export check | `logs/factory/week-05.json`, feature `week05-seed-export` (build raises if any finding) | pass, 0 findings |
| **Criterion met** | | **yes** |

### Independent review (P1-05B, executed)
The handbook's Task B prompt was run as a real model call over the actual outputs and logs
(`logs/prompt_runs/week05_P1-05B-889deaa61e121873.json`). It confirmed the criterion for all 12
exports — every clarification line traced to exactly one decided interaction and every non-public
acceptance example matched a ruling on that exact input — and it raised nine gaps. Four were real
code or process defects and are fixed above and in this week's commits:

| Review finding | Action |
|---|---|
| `CommittedArtifacts` was in no stage's test list, so the criterion was only ever checked against the synthetic fixture | Added to the `week05-seed-export` stage; it now runs in the pipeline |
| dev-04 spent two interactions on one identical input | Inputs are now single-use per case |
| dev-04 label inputs contained duplicates, and one input drew contradictory verdicts under different pairs | Same fix; recorded above as a finding about the owner |
| The validating code was uncommitted, so the pipeline's "validate: pass" was not reproducible from committed code | The branch was reset and re-run, so all code, artifacts and the run log are one snapshot (7 commits, one per feature) |

Three findings were accepted as disclosed rather than fixed: clarification/label disagreement on
dev-03, the surrogate owner's instability, and the superseded prompt-run records from earlier
protocol iterations, which are retained rather than deleted because the handbook requires original
evidence to be preserved when derived data is corrected. One finding — that the prompt log must be
joined by call digest and never by tag, since replays write no new record — matches what
`factory/review.py` already enforces.

Fairness and leakage, the other things P1-05A asks for:

| Check | Evidence | Result |
|---|---|---|
| Same owner persona and same 3-interaction budget in both conditions | `test_both_workflows_stay_inside_the_shared_budget`; `prompts/shared/owner-surrogate-system.md` | pass |
| No clarification input is also a label input | `test_clarification_inputs_are_held_apart_from_label_inputs`; `workflows.leakage_findings` over all 4 cases | pass, 0 findings |
| Owner never sees intended behavior or protected cases | `test_the_owner_sees_the_persona_and_no_evaluation_material` | pass |
| Probe never sees intended behavior or protected cases | `Probe.test_prompt_carries_the_seed_and_never_the_intended_behavior` | pass |
| Unanswered questions counted | `decision_record.unanswered`; 0 this pilot | pass |

Full suite: `python3 -m unittest discover -s tests -t .` — 78 tests pass.

### Reproducibility
The whole week re-runs from the response cache with no model calls at all:
`python3 start.py --week 5 --backend cli` (no `--live`) rebuilds every artifact, passes every test
and leaves the working tree clean, because decision records carry no wall-clock field and each call
is keyed by request digest. A cache miss in that mode raises rather than silently spending.

## Model calls actually made

| Fact | Value |
|---|---|
| Logged calls | 37 (`logs/prompt_runs/`): 1 failed API attempt, 30 probe/owner calls, 1 executed P1-05B review, 5 superseded by later protocol fixes and retained |
| Reported cost | $6.47 across all Week 5 calls, including the superseded ones and the executed P1-05B review |
| Model | `claude-opus-5` |
| Backend serving the probe and owner calls | `cli` |
| API attempt | made and logged: `400 invalid_request_error`, "Your credit balance is too low to access the Anthropic API", `request_id req_011Cha1Q3XPBHCTDPvsqwHz3` (`logs/prompt_runs/probe_dev-01-945d275c66b0691b.json`) |

The probing mechanism is wired to the Anthropic Messages API with the key in `.env` and that path was
exercised for real; it fails on billing, not on integration. Because every artifact records the
backend that served it, the CLI-backed evidence is distinguishable and re-runnable on the API path
with `python3 start.py --week 5 --live --backend api` once the key is funded. No artifact in this
week claims an API-backed call.

## Changes to earlier weeks' work
`tests/test_week4.py::test_unsupported_alternatives_labeled` asserted the specific fixture IDs
`dev-01-C` and `dev-02-C`. Those alternatives were artifacts of the hand-written fixtures and the
model did not reproduce them, so the test now injects an unsupported alternative and asserts the
labeling mechanism. The Week 4 completion criterion is unchanged and still enforced.

## Work ahead (Week 6)
Submit D2 and demonstrate the prototype: an 8–10 minute demonstration showing one valid example and
one rejected example across the full clarification path, preliminary cost and clarification findings
stated as pilot results rather than final ones, and the study protocol with remaining work. The
owner-instability finding goes into D2's remaining work.
