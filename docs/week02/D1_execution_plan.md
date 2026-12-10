# D1 — Execution Plan (Week 2)

Due Sun Nov 8, 2026, 11:59 PM (P1 13 Week Plan, Week 2). Worth 15% (Handbook, P1). This
document is the complete D1 package. It references `docs/week02/conditions_and_metrics.md`
(conditions, question limits, metrics, test separation — already fixed, not restated) and
`docs/week02/build_feasibility.md` (the 48-build timing estimate — already done, not
recomputed) rather than duplicating their content.

Author: Caleb Okoh-Aihe. Individual project; no team (Handbook, P1: "individual defense").

---

## 1. Concise research brief

**Question:** Does showing behavioral counterexamples improve clarification quality and
generated behavior compared with ordinary clarification questions? (P1 13 Week Plan, Week 1;
`docs/week01/research_question.md`)

**Why it matters:** an ordinary clarification question asks a stakeholder to reason
abstractly about a rule they have not seen violated; a behavioral counterexample instead
shows a concrete input on which two plausible interpretations disagree, replacing abstract
reasoning with a checkable decision (`docs/week01/motivating_example.md`). If counterexamples
measurably improve downstream agent behavior at acceptable extra clarification cost, that is
evidence for building counterexample generation into seed-clarification tooling generally.

**Bounded claim:** this is a small, single-domain comparison — 12 reservation specifications
(dates, intervals, capacity only), one model provider, one coding-agent adapter, a single
instructor as intent owner (P1 13 Week Plan, Week 12; Handbook, P1) — and its conclusion
"does not establish universal seed readiness" (Handbook, P1). The comparison is against a
question-only baseline, not against no clarification at all (P1 13 Week Plan, Week 10).

---

## 2. Individual work plan — task-level analysis and hours

Individual project, no team (Handbook, P1). Hours below are estimates for Weeks 1-13 total
effort, allocated by phase; Week 2's own task list follows the plan's three ordered steps
(P1 13 Week Plan, Week 2). **All hour figures are PROPOSAL — owner approval required**; the
plan fixes deliverables and deadlines, not effort.

| Phase (Weeks) | Focus (P1 13 Week Plan) | Key tasks | Est. hours |
|---|---|---|---|
| Plan (1-2) | Frame study; submit D1 | Reproduce motivating example; environment; conditions/metrics/test-separation write-up; timing check; D1 assembly | 20 |
| Prototype (3-6) | Cases; generation; owner decisions; submit D2 | Write 12 specs (4 dev/8 final); interpretation + counterexample generator with validation tests; decision capture + seed export; pilot both workflows; D2 demo | 55 |
| Complete (7-8) | Controlled builds; freeze | Runner integration, fresh contexts, fixed build limits; missing-controls list; freeze manifest, clean install check | 30 |
| Evaluate (9-10) | Run comparison; submit D3 | Execute 48 predeclared builds; score protected tests; analysis scripts; D3 write-up | 35 |
| Report (11-13) | Package; defend; submit D4 | Clean-env reproduction; report draft; revision against case IDs; rehearsal; D4 submission and defense | 35 |
| **Total** | | | **175** |

Week 2's own task-level breakdown (P1 13 Week Plan, Week 2, Task A, in order):

| Task | Status | Hours (proposal) |
|---|---|---|
| 1. Define three seed conditions, question limits, metrics, test separation | Done — `docs/week02/conditions_and_metrics.md` | 10 |
| 2. Estimate 48 builds from a small timing check | Done — `docs/week02/build_feasibility.md` | 3 |
| 3. Submit individual plan and 13-week schedule inside D1 | This document | 7 |

---

## 3. Individual 13-week schedule

Reproduced from the plan's overview table (P1 13 Week Plan, 13-Week Overview), individual
(no team). All four deadlines are explicit and bolded.

| Week | Dates (Sun-Sat) | Focus | Deliverable / milestone |
|---|---|---|---|
| 1 | Oct 25 - Oct 31, 2026 | Frame the ambiguity study | Runnable environment; confirmed motivating example |
| 2 | Nov 1 - Nov 7, 2026 | Submit D1 and fix the comparison | **SUBMIT D1 — Execution plan (due Sun Nov 8, 2026, 11:59 PM)** |
| 3 | Nov 8 - Nov 14, 2026 | Prepare specifications and reference behavior | Versioned cases, fixed 4/8 split, verified intended outcomes |
| 4 | Nov 15 - Nov 21, 2026 | Implement interpretation and counterexample generation | Counterexample generator with validation tests |
| 5 | Nov 22 - Nov 28, 2026 | Build owner decisions and seed export | Decision capture, seed export, pilot of both workflows |
| 6 | Nov 29 - Dec 5, 2026 | Submit D2 and demonstrate the prototype | **SUBMIT D2 — Prototype and pilot (due Sun Dec 13, 2026, 11:59 PM)** |
| 7 | Dec 6 - Dec 12, 2026 | Integrate controlled agent builds | Controlled runner with identical budgets for all conditions |
| 8 | Dec 13 - Dec 19, 2026 | Finish the tool and freeze the study | Study freeze; tagged release candidate; freeze manifest |
| 9 | Dec 20 - Dec 26, 2026 | Run the final comparison | Complete comparison records or disclosed missing cases |
| 10 | Dec 27, 2026 - Jan 2, 2027 | Submit D3 and interpret the evidence | **SUBMIT D3 — Evaluation findings (due Fri Feb 12, 2027, 11:59 PM)** |
| 11 | Jan 3 - Jan 9, 2027 | Package the tool and draft the final report | Internal report draft; reproducible package (no extra submission) |
| 12 | Jan 10 - Jan 16, 2027 | Revise evidence and rehearse the defense | Reconciled report; demo and limitations slide ready |
| 13 | Jan 17 - Jan 23, 2027 | Present and submit D4 | **SUBMIT D4 — Final capstone (due Fri Feb 12, 2027, 11:59 PM); presentation and defense** |

Note: the plan states D3 and D4 share the same Feb 12, 2027 due date, each at Week 10 and
Week 13 respectively, as printed in the plan's overview table (P1 13 Week Plan, 13-Week
Overview) — reproduced verbatim above, not corrected.

---

## 4. Bounded question, cases, baseline, metrics, hours, risks, access plan

**Bounded question:** Section 1, above.

**Cases:** 12 distinct reservation specifications, **4 development / 8 final evaluation**
(P1 13 Week Plan, Week 3), written in Week 3. Final-evaluation specifications are the only
ones scored (P1 13 Week Plan, Week 9); development specifications are used for piloting and
defect-fixing only (P1 13 Week Plan, Week 5, Week 8).

**Baseline:** the **question-only** condition — "question-only clarification with the same
maximum number of owner decisions" (Handbook, P1) — not no-clarification. *Original* serves
as the unclarified floor; *counterexample* is compared against *question-only*
(`docs/week02/conditions_and_metrics.md`, Section 1 and "Primary comparison").

**Metrics:** cross-referenced, not redefined — see `docs/week02/conditions_and_metrics.md`
Section 3 (M1-M12: behavioral success, build success, spec success, repeat agreement,
clarification-effort interactions and owner time, generation cost split by stage, valid
distinguishing-example rate, added-fact count, assistance flags, interpretation
plausibility).

**Hours:** Section 2, above (175 total, proposal).

**Risks:**

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Question limit (3) is unapproved; owner rejects it later | Medium | Invalidates Week 9 timing assumption and M5 counts if changed after collection | Flag for owner sign-off this week (Section 6) |
| Coding-agent build time is unmeasured until Week 7 | High | 48-build feasibility (Section 5) covers clarification-stage latency only, not the dominant cost | Re-measure and correct `build_feasibility.md` once the Week 7 runner exists |
| Motivating example still pending instructor confirmation | Medium | Week 4's generator trace and the Week 1 deliverable rest on an unconfirmed example | Resolve before Week 3 writes the 12 specifications |
| Owner (instructor) response latency unmodelled | Medium | Real schedule constraint may exceed the model-latency estimate (`build_feasibility.md`, Limits #3) | Track actual owner turnaround starting Week 5 pilot |
| Calendar drift: today (2026-12-10) is past the plan's Week 2 dates (Nov 1-7, 2026) | High | Submission timing in this document no longer matches the actual calendar | Disclosed in Section 6; owner must confirm whether dates are honored as printed or re-baselined |
| 12-specification set too small for generalizable results | Low (accepted, stated) | Conclusions must stay bounded (Handbook, P1) | Scope statement in Section 1 carries this forward to D3 |

**Access plan:**

- **Intent owner:** the instructor, confirmed as intent-owner role per Week 1 (P1 13 Week
  Plan, Week 1; Handbook, P1). Clarification-stage answers come only from this owner.
- **Credentials:** API key stored in `.env`, git-ignored (verified: `.gitignore` lists `.env`;
  `docs/week01/research_question.md` environment checklist).
- **Provider:** one model provider, one coding-agent adapter (P1 13 Week Plan, Week 12) — the
  timing check in `docs/week02/build_feasibility.md` used `claude-haiku-5-5` as the
  representative model for this estimate.

---

## 5. Comparison, reference evidence, resources, completion criteria

**Comparison:** the balanced 48-build design — **8 final specifications x 3 conditions x 2
independent starts** (P1 13 Week Plan, Week 9; Handbook, P1), condition order randomized and
predeclared before collection (`docs/week02/conditions_and_metrics.md`, Section 5). Feasibility
is established in `docs/week02/build_feasibility.md`: a 3-trial live timing check measured
3.468 s median latency per clarification-stage call; at the assumed (not measured) 1/3/4
calls-per-build split by condition, the full 128-call comparison costs ~7.4 minutes of serial
model latency — **feasible**, with the stated limits that output was capped at `max_tokens`,
calls-per-build are assumed, and coding-agent build time is excluded (see that document's
"Limits of this estimate").

**Reference evidence:** instructor-confirmed intended behavior and separately maintained
expected outputs (Handbook, P1). Final-evaluation protected tests derive from owner-confirmed
intent, stay hidden from the coding agent, and are never exposed (P1 13 Week Plan, Week 3;
`docs/week02/conditions_and_metrics.md`, Section 4). Each D3 claim must link to specific case
IDs (P1 13 Week Plan, Week 10).

**Resources:** Week 1 notes; calendar; budget; instructor (P1 13 Week Plan, Week 2). Core
resources per the handbook: Python, a small rule interpreter, JSON validation, Git, one model
API, one existing coding-agent runner, local test environment, instructor as intent owner
(Handbook, P1).

**Completion criteria, reproduced per week (P1 13 Week Plan, Weeks 1-13):**

| Week | Completion criterion |
|---|---|
| 1 | A runnable environment and instructor-confirmed motivating example |
| 2 | D1 contains both individual plans and a feasible comparison |
| 3 | Versioned cases, fixed split and verified intended outcomes |
| 4 | Tests detect invalid or nondistinguishing examples |
| 5 | Exported seeds contain only confirmed decisions |
| 6 | D2 demonstrates the complete clarification path |
| 7 | Same runner and budgets work for all conditions |
| 8 | Core implementation is complete by Week 8 |
| 9 | Complete comparison records or disclosed missing cases |
| 10 | D3 supports bounded conclusions with reproducible calculations |
| 11 | A complete internal report draft and reproducible software package; no extra submission |
| 12 | Report figures reconcile with data; a working demo and limitations slide are ready |
| 13 | D4 is submitted and defended; the final capstone report is a required component |

This week's (Week 2) own criterion — "D1 contains both individual plans and a feasible
comparison" (P1 13 Week Plan, Week 2) — is satisfied by Sections 2-3 (individual plans) and
Section 5 above plus `docs/week02/build_feasibility.md` (feasible comparison).

---

## 6. Infeasible assumptions (P1-02A: identified before submission)

Per P1-02A, "identify any infeasible assumption before submission" (P1 13 Week Plan, Week 2).
None of the items below blocks submitting D1; all require owner attention before the data they
affect is collected.

1. **Calls-per-build are assumed, not measured.** The 1/3/4 calls-per-build split used in the
   48-build feasibility estimate reflects the Section 2 question-limit proposal, not a
   measurement — the Week 7 runner that would measure it does not exist yet
   (`docs/week02/build_feasibility.md`, Limits #2).
2. **Coding-agent build time is unmeasured until Week 7.** Only clarification-stage model
   calls were timed this week; the agent's own build work is additional, unmeasured, and
   likely dominates total cost (`docs/week02/build_feasibility.md`, Limits #4).
3. **The question limit (3 interactions per specification per build) is an unapproved
   proposal (P2),** not a plan- or handbook-fixed number — the plan requires only a "bounded
   question" and the handbook a "fixed question budget" with no value stated
   (`docs/week02/conditions_and_metrics.md`, Section 2 and Section 6, P2).
4. **The motivating example is still pending instructor confirmation**
   (`docs/week01/motivating_example.md`, header). Sections 1-5 of
   `docs/week02/conditions_and_metrics.md`, and this document's Section 1, assume that example
   stands; if it changes, the Week 4 generator's worked trace must be redone, though the
   conditions/metrics/test-separation framework does not change.
5. **Owner (instructor) response latency is unmodelled.** The 48-build timing check measured
   only model-call latency; wall-clock time spent waiting on the human intent owner is not
   estimated here and is called out as the likely real schedule constraint
   (`docs/week02/build_feasibility.md`, Limits #3).
6. **The real calendar has drifted from the plan's dates.** Today is 2026-12-10. The plan
   dates Week 2 (this submission) as Nov 1-7, 2026, with D1 due Nov 8, 2026 — already in the
   past relative to today. This document reproduces the plan's dates verbatim (Section 3) as
   instructed, rather than silently re-dating the schedule; whether the course re-baselines the
   13 weeks against the actual calendar or holds the printed dates is **a decision only the
   instructor can make**, and is flagged here rather than assumed either way.

All six require instructor sign-off; none has been resolved by this document alone.
