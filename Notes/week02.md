# Week 2 — Submit D1 and fix the comparison

**Dates:** Sun Nov 1 – Sat Nov 7, 2026 · Phase: Plan (Week 2 of 13)
**Milestone:** SUBMIT D1 — Execution plan, due Sun Nov 8, 2026, 11:59 PM.
**Branch:** `fresh/week2` (based on `fresh/week1`)

## Requirements (P1 13 Week Plan, Week 2)

Task A, in order:
1. Define three seed conditions, question limits, metrics and test separation.
2. Estimate 48 builds from a small timing check.
3. Submit the individual plan and exactly 13-week schedule inside D1.

## Completion criterion

"D1 contains both individual plans and a feasible comparison."

## Work done

| # | Item | Evidence path | Commit |
|---|------|---------------|--------|
| 1 | Three seed conditions, question limits, metrics (M1–M12), test separation fixed in writing | `docs/week02/conditions_and_metrics.md` | `972ca4b` |
| 2 | Small live timing check and 48-build extrapolation | `tools/timing_check.py`, `logs/timing/20261210T220114+0000_timing.json`, `docs/week02/build_feasibility.md` | `e3194b2` |
| 3 | D1 package: research brief, individual work plan, individual 13-week schedule, bounded question/cases/baseline/metrics/hours/risks/access plan, comparison and completion criteria, infeasible assumptions | `docs/week02/D1_execution_plan.md` | `14b3ba3` |

## Verification (Task B)

**Both individual plans — MET.** `docs/week02/D1_execution_plan.md` §2 gives the individual
work plan (task-level analysis, 175 proposed hours total, 20 in Week 2) and §3 gives the
individual 13-week schedule. The schedule was checked row by row against the plan's overview
table: 13 rows, dates and milestones verbatim, all four deadlines explicit
(D1 Nov 8 2026; D2 Dec 13 2026; D3 and D4 both Feb 12 2027, as printed).

**Feasible comparison — MET, with stated limits.** Three live calls, 3 ok / 0 failed:

```
median_seconds       3.468
median_input_tokens  230
median_output_tokens 600   (at the max_tokens cap)
total_model_calls    128   (48 builds; 1/3/4 calls per build assumed)
estimated_serial_minutes 7.4
```

Record: `logs/timing/20261210T220114+0000_timing.json`, e.g.
`request_id: req_011ChtoGPqxeRLuTYzR2vLUo`. Model latency and token volume are not the
binding constraint on 48 builds.

**Environment still sound:** `python3 env_check.py` → 6/6 PASS, exit 0.

## Open items requiring the owner

Nothing below is treated as decided; each is marked as a proposal in the documents.

1. **Question limit = 3 clarification interactions per specification per build.** Neither the
   plan nor the handbook states a number. Proposed, not fixed.
2. **The Week 1 seed passage announces its own ambiguity.** `SEED_PASSAGE` ends with a
   sentence naming the gap ("The policy does not say whether..."). If that ships inside the
   runner's seed, the *original* condition is not a clean unclarified control. Recommendation:
   keep it as author commentary and exclude it from seed text in all three conditions —
   decided before Week 3 writes the 12 specifications.
3. **Instructor confirmation of the motivating example and the intent-owner role** — still
   outstanding from Week 1.
4. **Calendar drift.** The plan dates Week 2 as Nov 1–7, 2026 with D1 due Nov 8, 2026; today
   is Dec 10, 2026. Plan dates are reproduced verbatim and not silently re-baselined; whether
   to re-baseline is an instructor decision.
5. Remaining proposals (condition-matched question text, interaction counting rules,
   plausibility scale, added-detail guard, `cases/` directory layout, randomization seed
   recording, per-build record fields) are listed in `docs/week02/conditions_and_metrics.md`
   §Assumptions.

## Decisions

- No tests were written: the Week 2 plan row does not ask for them. Evidence is the live
  timing log and the committed documents.
- The timing check measures clarification-stage model calls only. Coding-agent build time is
  explicitly excluded and flagged as unmeasured until Week 7.
- Output tokens hit the 600 cap in all three trials, so token figures are reported as a floor,
  not a central estimate.

## AI assistance and verification

Conditions/metrics drafted by a high-effort subagent (study-validity work); D1 assembly by a
default-effort subagent; timing tool and feasibility estimate written and run here. Every
number in this note was re-read from the committed log file or the committed document, and the
13-week schedule was compared line by line with the plan PDF.

## Next actions

1. Caleb: rule on the open items above, chiefly the question limit and the seed-passage
   commentary.
2. Week 3 (`fresh/week3`): write 12 distinct reservation specifications, fix the 4/8 split,
   label intended behavior before any tool use, and separate public examples from protected
   tests.
