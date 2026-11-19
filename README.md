# Seed Interpretation Probe (CISC 699 · P1)

Research question: does showing behavioral counterexamples improve clarification quality and generated
behavior compared with ordinary clarification questions? Scope: text seeds for reservation rules only
(dates, intervals, capacity); one model provider, one coding-agent adapter, local interface.

| Path | Week | Contents |
|---|---|---|
| `docs/research_brief.md` | 1 | Motivating example, research question, scope, environment checklist |
| `docs/D1_execution_plan.md` | 2 | Conditions, question limits, metrics, test separation, 48-build estimate |
| `cases/` | 3 | `schema.md`, `fact_matrix.md`, 4 development cases, public examples, 8 protected final specs |
| `sip/` | 4 | `rules.py` (interval/capacity/window interpreter), `interpretation.py` (schema + support labels), `counterexample.py` (generator + validation), `trace.py` |
| `interpretations/` | 4 | Structured alternatives with source excerpts per development case |
| `tests/test_week4.py` | 4 | Validation tests (invalid / nondistinguishing detection) |
| `outputs/` · `logs/` | 4 | Traces (`trace_report.md`, `traces/*.json`) and test log |
| `docs/weekly_notes/` | 1–4 | Internal weekly notes (Task A work + Task B verification) |

```
python3 -m unittest -v     # validation tests (stdlib only, Python ≥3.10)
python3 -m sip.trace       # regenerate traces in outputs/
```
