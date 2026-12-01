# Week 5 note (Nov 22–28, 2026) — Owner decisions and seed export

- **Work:** probe now generates interpretations through a real model call (`sip/probe.py`); decision
  capture for both workflows (`sip/owner.py`); seed export with `verify_export` (`sip/export.py`);
  pilot on the 4 dev cases (`sip/workflows.py`). Factory ran it: `logs/factory/week-05.json`.
- **P1-05B verification:** criterion *exported seeds contain only confirmed decisions* **met** — 12
  exports re-derive exactly from their decision records, 0 findings; independently reviewed by an
  executed P1-05B call (`logs/prompt_runs/week05_P1-05B-889deaa61e121873.json`), whose four real
  findings were fixed.
- **Key finding:** the surrogate intent owner is not invariant to the input it is shown — consistent
  in 1 of 4 cases, mean agreement 0.75. Labels are now a strict majority of three passes on disjoint
  inputs; the residual noise is a validity threat for D3.
- **Blocker:** `.env` key authenticates but has no credit (400, `req_011Cha1Q3XPBHCTDPvsqwHz3`), so
  calls ran on the `cli` backend; every artifact records its backend.
- **Next:** Week 6 — D2 package and the 8–10 minute prototype demonstration.

Full note: `../../Notes/week05.md`.
