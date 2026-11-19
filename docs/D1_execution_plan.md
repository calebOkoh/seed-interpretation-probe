# D1 – Execution plan (Week 2 · P1-02A)

## Seed conditions (fixed)
| Condition | Seed given to agent |
|---|---|
| Original | Seed text unchanged |
| Question-only (baseline) | Seed + owner answers to ordinary clarification questions |
| Counterexample | Seed + owner decisions on generated distinguishing examples |

## Question limits & fairness
- Max **3** owner interactions per spec in both clarification conditions; same owner, same time cap (10 min/spec).
- Owner interaction only in the clarification stage, never during builds.
- Exported seeds contain only confirmed decisions (no added facts).

## Metrics
- Behavioral success: protected-test pass rate per build, summarized per spec.
- Clarification effort: owner interactions, owner minutes, tokens/cost.
- Clarification quality: ambiguities resolved / ambiguities present (per fact matrix).

## Test separation
- `cases/development/` (4) — tool development and pilot only.
- `cases/protected/` (8) — final evaluation; never read by tools, prompts or agents before Week 9.
- `cases/public_examples/` — only examples on which all supported interpretations agree (enforced by test).

## Build budget — 48 builds
8 final specs × 3 conditions × 2 starts = 48. Timing check: interpretation + counterexample pipeline on
4 dev cases = 0.03 s (local). Agent-build time not yet measurable (no API key/agent); assumption
≤15 min/build ⇒ ≤12 h compute. **Infeasible-assumption flag:** depends on API access by Week 7.

## Deadlines
D1 Sun Nov 8 2026 · D2 Sun Dec 13 2026 · D3 Fri Feb 12 2027 · D4 Fri Feb 12 2027 (all 11:59 PM).
The 13-week schedule is `../P1 13 Week Plan.pdf`.

## Risks
| Risk | Mitigation |
|---|---|
| No model API access | Fixture-recorded proposals; request key before Week 7 |
| Intent owner unavailable | Mark intents `unconfirmed`; no results claimed on unconfirmed cases |
| Leakage of final answers | Directory separation + public-example agreement test |
