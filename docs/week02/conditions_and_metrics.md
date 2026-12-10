# Week 2 (D1): Seed Conditions, Question Limits, Metrics and Test Separation

This fixes in writing the "three seed conditions, question limits, metrics and test
separation" Week 2 requires (P1 13 Week Plan, Week 2), precisely enough that Week 7's runner
and Week 9's scoring can be built from it without further invention. Scope, research question
and the worked ambiguity are already fixed in `docs/week01/` and
`examples/overlapping_booking.py` and are not restated.

Citations are (P1 13 Week Plan, Week N) and, for the course handbook's P1 section — which the
plan defers to for P1's study design — (Handbook, P1). What neither states is marked
**not fixed by the plan**; every number supplied to fill such a gap is marked **PROPOSAL**
and needs owner approval (Section 6).

---

## 1. The three seed conditions

The three conditions are *original*, *question-only* and *counterexample*
(P1 13 Week Plan, Week 2), compared "under the same agent and independent behavioral tests"
(Handbook, P1).

| | **original** | **question-only** (baseline) | **counterexample** |
|---|---|---|---|
| Clarification interaction before the build | None | Clarification questions presented to the intent owner, in text, with no counterexample | The **same** clarification questions, each accompanied by an executable behavioral counterexample |
| What the intent owner sees | Nothing; the owner is not contacted for this build | Question text, the ambiguous source passage (P1 13 Week Plan, Week 4), and the alternative interpretations in prose | The same, plus: the separating input, and the differing concrete outputs the two interpretations produce on it (P1 13 Week Plan, Week 4) |
| Seed given to the coding agent | The original specification text, verbatim | Original text **plus** the exported revised seed containing only confirmed owner decisions (P1 13 Week Plan, Week 5) | Same export format, same rule: only confirmed decisions |
| Public acceptance examples given to the agent | The specification's public examples | The same public examples, plus any public acceptance examples the export adds (P1 13 Week Plan, Week 5) | Identical treatment to question-only |

**The only intended difference between question-only and counterexample is whether
behavioral counterexamples accompany the clarification questions.** Everything else is
held constant:

- the same intent owner — the instructor (P1 13 Week Plan, Week 1; Handbook, P1);
- the same question budget / same maximum number of owner decisions (Handbook, P1: the
  baseline is "question-only clarification with the same maximum number of owner decisions");
- the **same question set and wording**, generated once per specification from the same
  extracted ambiguity list and interpretation schema (P1 13 Week Plan, Week 4); the
  counterexample condition appends a counterexample block and changes nothing else —
  **PROPOSAL P1**, the plan does not state how question text is matched across conditions;
- the same seed-export code and format, admitting only confirmed decisions and adding no
  requirements silently (P1 13 Week Plan, Week 5);
- the same coding agent, a fresh context per build, fixed build limits, and identical public
  development feedback, so all three conditions "are treated identically and owner interaction
  stays in the clarification stage" (P1 13 Week Plan, Week 7);
- the same protected tests and the same number of starts (P1 13 Week Plan, Week 9).

For *original*, the exported seed is byte-identical to the specification text, the
clarification stage does not run, and all clarification-effort metrics are recorded as
zero rather than as missing.

---

## 2. Question limits

The plan requires a "bounded question" (P1 13 Week Plan, Week 2); the handbook requires a
"fixed question budget" and the "same maximum number of owner decisions" in the baseline
(Handbook, P1). **Neither states a number: the question limit is not fixed by the plan.**
The ceiling below is a proposal.

| Rule | Value | Status |
|---|---|---|
| Who the intent owner is | The instructor | Fixed (P1 13 Week Plan, Week 1; Handbook, P1) |
| Budget is identical in question-only and counterexample | Yes | Fixed (Handbook, P1) |
| Maximum clarification interactions per specification per build | **3** | **PROPOSAL P2** |
| What counts as one interaction | One question presented to the owner, covering at most one ambiguity, together with its answer slot. The counterexample block attached to a question is part of that one interaction, not a second one. A rephrasing or follow-up of an already-presented question counts as a **new** interaction and draws on the same budget. | **PROPOSAL P3** |
| When an interaction is counted | At presentation, whether or not it is answered | **PROPOSAL P3** |
| Owner does not answer | Recorded as an abstention. That ambiguity stays unresolved: no decision is written to the export, the seed keeps its original wording on that point, and no substitute answer is inferred ("record answers without silently adding requirements", P1 13 Week Plan, Week 5). The interaction still counts against the budget. Unanswered questions must be identified in the records (P1 13 Week Plan, Week 5). | **PROPOSAL P3**, resting on the Week 5 no-silent-requirements rule |
| Budget exhausted with ambiguities left | The build proceeds on the seed as revised so far; remaining ambiguities are recorded as `unresolved` | **PROPOSAL P3** |

Rationale for 3: scope is reservation rules over dates, intervals and capacity only
(P1 13 Week Plan, Week 12) and the Week 1 example carries one consequential ambiguity, so 3
leaves room for a specification with both an interval and a capacity ambiguity without letting
clarification become an open dialogue; it caps owner load at 3 x 8 specifications x 2 clarified
conditions = 48 interactions, keeping this week's 48-build timing estimate
(P1 13 Week Plan, Week 2) dominated by build cost, not owner latency. A different ceiling
changes only this row — and must change for both clarified conditions together.

---

## 3. Metrics

Week 10 compares "behavioral success and clarification effort against the question-only
baseline" and inspects "invalid counterexamples and alternative explanations such as added
detail" (P1 13 Week Plan, Week 10); the handbook's measure list adds interpretation
plausibility, valid distinguishing-example rate and generation cost (Handbook, P1). Each
metric below is computable from artifacts the Week 7 runner records.

| # | Name | What is counted | Unit | Source artifact | Computation |
|---|---|---|---|---|---|
| M1 | `behavioral_success` | Protected tests passed on the build's frozen artifact, for one of the eight final specifications | Pass fraction in [0,1] | Protected test report per build (P1 13 Week Plan, Week 9: "score frozen artifacts with the protected tests") | `passed / total` for that specification's protected suite |
| M2 | `build_success` | Whether the build satisfies the specification outright | Boolean | Same report | `1` iff M1 = 1.0, else `0` |
| M3 | `spec_success` | Per-specification success by condition | Mean in [0,1] | M2 over the 2 starts | Mean of M2 across the specification's starts, reported per condition; repeats are summarized by specification **before** conditions are compared (P1 13 Week Plan, Week 9; Handbook, P1) |
| M4 | `repeat_agreement` | Whether the 2 starts of one specification-condition cell agree on M2 | Boolean | M2 per start | `1` iff both starts give the same M2 |
| M5 | `clarification_effort_interactions` | Clarification interactions presented, answered, and abstained | Counts (3 integers, each <= the Section 2 ceiling) | Decision-capture record (P1 13 Week Plan, Week 5) | Direct count; `0/0/0` for *original* |
| M6 | `clarification_effort_owner_time` | Wall-clock seconds the owner spends in the clarification stage, summed over that build's interactions | Seconds | Timestamps on each presentation and each recorded answer, written by the decision-capture code (P1 13 Week Plan, Week 5) | Sum of per-interaction (answer time - presentation time); abstentions contribute the recorded wait, flagged separately |
| M7 | `clarification_generation_cost` | Model calls, input tokens, output tokens and elapsed seconds spent generating interpretations, questions and counterexamples for that build | Calls; tokens; seconds | Usage records retained by the runner (P1 13 Week Plan, Week 9: "retain all failures and usage") | Sum over clarification-stage calls; `0` for *original*. Reported separately from M8 so the extra cost of counterexamples is attributable |
| M8 | `build_generation_cost` | Model calls, tokens and elapsed seconds inside the coding-agent build, under the fixed build limits | Calls; tokens; seconds | Same usage records, tagged `stage=build` (P1 13 Week Plan, Week 7, Week 9) | Sum over build-stage calls |
| M9 | `valid_distinguishing_example_rate` | Of the counterexamples generated for a build, those that both execute and make the two interpretations return different results | Rate in [0,1] plus the two raw counts | Generator validation records; the Week 4 tests "detect invalid or nondistinguishing examples" (P1 13 Week Plan, Week 4) | `valid_and_distinguishing / generated`. Defined for the counterexample condition only; `n/a` elsewhere. Invalid and nondistinguishing cases are retained, never discarded, because Week 10 must inspect them (P1 13 Week Plan, Week 10) |
| M10 | `added_fact_count` | Confirmed facts the export adds to the original seed | Count | Diff between original seed and exported revised seed, per build; Week 5 requires "added facts compared across workflows" (P1 13 Week Plan, Week 5) | Count of distinct confirmed decisions written into the export. Also record `added_tokens` (token-length delta of the seed) as a coarse detail proxy |
| M11 | `assistance_flags` | Unequal assistance, unanswered questions, and leaked evaluation information | Boolean set | The Week 5 comparison explicitly identifies these (P1 13 Week Plan, Week 5) | Set per build; any `true` must be disclosed in Week 10 |
| M12 | `interpretation_plausibility` | Owner's judgement that each presented alternative interpretation is a plausible reading of the passage | Rating per presented alternative | Decision-capture record | Handbook measure (Handbook, P1). The rating scale is **not fixed by the plan** — **PROPOSAL P4**: a plausible/implausible binary per alternative, since the owner is a single rater and the plan asks for no inter-rater statistic |

**Added-detail guard (M10).** The counterexample condition could win simply because its
clarification stage put *more words* into the seed. The guard is to report M3 alongside M10 for
both clarified conditions and, where distributions permit, compare the two at matched
`added_fact_count`; an advantage that disappears at matched added detail is reported as
explained by detail, not by counterexamples (P1 13 Week Plan, Week 10). **PROPOSAL P5** — the
plan requires the alternative explanation be *inspected* but prescribes no method.

**Validity guard (M9).** A counterexample that does not execute, or on which both
interpretations agree, carries no information and must not count as clarification help. Week 4
rejects such examples at generation (P1 13 Week Plan, Week 4) and Week 10 inspects those that
reached the owner (P1 13 Week Plan, Week 10), so the runner records every candidate with its
validity verdict, not only the accepted ones.

**Primary comparison.** M3 against M5-M7, for *counterexample* versus the *question-only*
baseline, with *original* as the unclarified floor (P1 13 Week Plan, Week 10). The conclusion
must state whether any improvement justifies the extra clarification effort, and stay bounded:
this small task set does not establish universal seed readiness (Handbook, P1).

---

## 4. Test separation

Fixed by the plan:

- 12 distinct reservation specifications, 4 development and 8 final evaluation
  (P1 13 Week Plan, Week 3); the final-evaluation eight are the only ones scored in Week 9
  (P1 13 Week Plan, Week 9).
- Public examples are stored separately from protected tests (P1 13 Week Plan, Week 3).
- Intended behavior is labeled before any tool use and is not invented; final-evaluation
  answers are not exposed (P1 13 Week Plan, Week 3). Final tests derive from owner-confirmed
  intent, remain hidden from the coding agent, and their expected outputs are maintained
  separately (Handbook, P1).
- No tuning on the final cases; defects fixed in Week 8 are development-discovered only
  (P1 13 Week Plan, Week 8).

**Mechanical rule (requirement on Weeks 3-9).** The concrete layout is
**not fixed by the plan** — **PROPOSAL P6**:

| Path | Contents | Who may read it |
|---|---|---|
| `cases/development/` | The 4 development specifications, their public examples and their tests | Everyone: clarification stage, runner, coding agent, author |
| `cases/final/public/` | The 8 final specifications' seed text and public acceptance examples only | Clarification stage, runner, coding agent |
| `cases/final/protected/` | **Sealed.** The 8 final specifications' protected tests and expected outputs | The Week 9 scoring harness only |

Requirements that follow, to be enforced by the Week 7 runner and listed in the Week 8
freeze manifest:

1. No prompt, seed export, clarification question, counterexample, public example or build
   workspace may contain content read from `cases/final/protected/`. This binds the
   clarification stage as much as the coding agent.
2. The build workspace is built from `cases/final/public/` plus the exported seed and nothing
   else; the sealed directory is never copied into a workspace and the agent has no read path
   to it (P1 13 Week Plan, Week 7).
3. Scoring reads the sealed directory only **after** the artifact is frozen, and writes back
   pass/fail results, never test content (P1 13 Week Plan, Week 9).
4. A runner path guard fails the build on any violation of 1 or 2, records it rather than
   silently repairing it, and appears on the Week 7 missing-controls list
   (P1 13 Week Plan, Week 7). Detected leakage is an `assistance_flags` value (M11) and must
   be disclosed (P1 13 Week Plan, Week 5, Week 9).

---

## 5. Balanced build design

- **48 planned builds = 8 final-evaluation specifications x 3 conditions x 2 independent
  starts** (P1 13 Week Plan, Week 9; Handbook, P1).
- Condition order is **randomized** (P1 13 Week Plan, Week 9), and the balanced set is
  **predeclared** before collection (P1 13 Week Plan, Week 9). The randomization seed is
  recorded with the run inventory so the order is reproducible — **PROPOSAL P7**.
- If pilot cost exceeds budget, the balanced count is reduced **before** collection, never
  after (Handbook, P1). This week's small timing check is what makes that call
  (P1 13 Week Plan, Week 2).
- Failures and usage are retained, not re-run away; missing or duplicate builds are
  disclosed (P1 13 Week Plan, Week 9).

**One build** is one fresh-context run of the single coding agent, on one exported seed, for
exactly one final-evaluation specification, under one condition, at one start index (1 or 2),
under build limits identical across conditions (P1 13 Week Plan, Week 7), producing one frozen
artifact scored once by the protected tests (P1 13 Week Plan, Week 9). The build is the unit of
M1, M2, M5-M8, M10, M11; the specification-condition cell (2 builds) the unit of M3 and M4; the
specification the unit of summary before conditions are compared (Handbook, P1).

Each build record must carry at minimum `spec_id`, `condition`, `start_index`, `seed_version`,
`evaluator_version`, `runner_version`, the randomization seed, the clarification-transcript and
decision-capture references, usage, the protected-test report and `assistance_flags`. Seed and
evaluator versions are already required by the Week 8 freeze manifest
(P1 13 Week Plan, Week 8); the rest is what makes M1-M12 computable — **PROPOSAL P8**.

---

## 6. Assumptions

Every item below needs the instructor's approval; none is stated by the plan or handbook.

| ID | Assumption / proposal | Why it is needed | Cost of changing it later |
|---|---|---|---|
| P1 | Question-only and counterexample use identical question text from the same extracted ambiguity list; counterexample only appends a counterexample block | Without it, the two clarified conditions differ in more than one way and the comparison is confounded | Low now; invalidates Week 9 data if changed after collection |
| P2 | Question limit = **3** clarification interactions per specification per build, identical across clarified conditions | The plan requires a bounded question but states no number | Low now; changes owner workload and the Week 2 timing estimate |
| P3 | Counting rules: counted at presentation; rephrasing counts as a new interaction; non-answer = recorded abstention that still consumes budget and leaves the seed unchanged; exhausted budget leaves ambiguities `unresolved` | Makes M5 unambiguous and keeps Week 5's no-silent-requirements rule intact | Low now; silently changes M5 if changed later |
| P4 | `interpretation_plausibility` is a plausible/implausible binary per presented alternative | The handbook names the measure but no scale | Low |
| P5 | The added-detail guard is a matched-`added_fact_count` comparison | Week 10 requires the alternative explanation be inspected but prescribes no method | Low now; a Week 10 rewrite later |
| P6 | Directory layout `cases/development/`, `cases/final/public/`, `cases/final/protected/`, with the last sealed to the scoring harness alone | The plan requires the separation but names no paths | Low now; a Week 7 runner change later |
| P7 | The randomization seed for condition order is recorded with the run inventory | Needed for the reproducible calculations Week 10 is judged on | Low |
| P8 | The per-build record field list in Section 5 | Any missing field makes a metric uncomputable after the fact | Low now; unrecoverable after Week 9 runs |

Two consistency notes for the owner, both arising from Week 1 rather than from this document:

1. `docs/week01/motivating_example.md` and `examples/overlapping_booking.py` are still marked
   **pending instructor confirmation**. Sections 1-5 above assume that example stands; if the
   motivating ambiguity changes, the conditions and metrics here do not change, but the Week 4
   generator's worked trace does.
2. The Week 1 seed passage ends with a sentence that *announces* its own ambiguity ("The policy
   does not say whether a booking's interval includes its end time..."). If that sentence is part
   of the seed text handed to the coding agent, the *original* condition is no longer a true
   unclarified control — the agent is told where to look. Recommended: keep that sentence as
   author commentary in the document and exclude it from the seed text the runner ships, in all
   three conditions. This needs the owner's decision before Week 3 writes the 12 specifications.
