# Research brief (Week 1 · P1-01A)

## Motivating example — overlapping booking
Seed: *"A new booking is rejected if it overlaps an existing booking for the same room."*
- Interpretation A (half-open `[start, end)`): 10:00–11:00 and 11:00–12:00 do **not** overlap → accept.
- Interpretation B (closed `[start, end]`): touching bookings overlap → reject.
- Separating input: existing R1 10:00–11:00; request R1 09:00–10:00 (or 11:00–12:00).
Reproduced mechanically in `outputs/trace_report.md` (dev-01).

## Research question
Does showing behavioral counterexamples improve clarification quality and generated behavior compared
with ordinary clarification questions?

## Fixed scope
- In: text seeds for reservation rules (dates, intervals, capacity); 12 specs (4 dev / 8 final); three
  seed conditions; one model provider; one coding-agent adapter; local interface.
- Out: screenshots, general requirements platform, multi-provider comparison, UI studies.

## Environment checklist
| Item | Status (2026-11-19) |
|---|---|
| Python ≥3.10 | ✅ 3.14.4 |
| Git repository | ✅ initialised |
| Test runner | ✅ stdlib `unittest` (no pytest needed) |
| Model API key + disposable request | ❌ no key in environment — **blocker** |
| Coding agent available | ⏳ needed Week 7 |
| Instructor as intent owner | ⏳ not contacted (skipped by student) |
