# 48-build feasibility estimate (Week 2)

Required by the Week 2 deliverable "48-build feasibility estimate from a small timing
check" (P1 13 Week Plan, Week 2). The design under estimate is the predeclared balanced
set: **48 builds = 8 specifications x 3 conditions x 2 starts** (P1 13 Week Plan, Week 9).

## The timing check

`python3 tools/timing_check.py --live -n 3` issued three real calls with a representative
clarification-stage prompt (the Week 1 reservation seed, asked for two structured
interpretations plus a separating input).

| Measure | Value |
|---|---|
| Model | `claude-haiku-5-5` |
| Trials | 3 requested, 3 succeeded, 0 failed |
| Median latency | **3.468 s** per call |
| Median input tokens | 230 |
| Median output tokens | 600 (at the `max_tokens` cap) |

Raw record, with per-trial `request_id`s:
`logs/timing/20261210T220114+0000_timing.json`
(e.g. `req_011ChtoGPqxeRLuTYzR2vLUo`).

## Extrapolation to 48 builds

Model calls per build are **assumed**, not measured — the runner does not exist until
Week 7 (P1 13 Week Plan, Week 7).

| Condition | Assumed model calls per build | Builds | Calls |
|---|---|---|---|
| original | 1 | 16 | 16 |
| question-only | 3 | 16 | 48 |
| counterexample | 4 | 16 | 64 |
| **Total** | | **48** | **128** |

At the measured median: **128 calls x 3.468 s = 7.4 minutes** of serial model latency,
**~29,440 input tokens** and **~76,800 output tokens** across the full comparison.

## Verdict

**Feasible.** Model latency and token volume are not the binding constraint on the 48
builds; a full serial pass costs minutes, not hours, and token volume is small.

## Limits of this estimate (stated, not smoothed over)

1. **Output was capped.** All three trials returned exactly 600 output tokens, the
   `max_tokens` ceiling, so the real responses were truncated. Token figures are a
   **floor**, not a central estimate.
2. **Calls per build are assumed.** The 1/3/4 split reflects the three-interaction
   clarification limit as currently understood; it must be re-measured once the Week 7
   runner is integrated, and this document corrected.
3. **Clarification latency excludes the owner.** The intent owner is the instructor; the
   wall-clock cost of waiting for human answers is not modelled here and is likely the
   real schedule constraint.
4. **Coding-agent build time is excluded.** Only the clarification-stage model calls were
   timed. The agent's own build work is additional and is not measurable until Week 7.
5. **One model, one measurement window.** Latency varies with provider load; three trials
   fix an order of magnitude, not a distribution.

## Reproduce

```
python3 tools/timing_check.py            # dry run, no cost
python3 tools/timing_check.py --live -n 3
```
