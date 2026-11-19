# Week 4 note (Nov 15–21, 2026) — Interpretation and counterexample generation

## Work (Task A · P1-04A)
1. Interpretation schema with source excerpts — `sip/interpretation.py`, `interpretations/dev-0*.json`.
2. Interval/capacity/window rule interpreter + distinguishing-input search — `sip/rules.py`, `sip/counterexample.py`.
3. Rejection of agreeing examples (`nondistinguishing`) and malformed ones (`invalid`) — `check_counterexample`.

## Evidence
| Item | Path |
|---|---|
| Trace seed passage → differing outputs | `outputs/trace_report.md`, `outputs/traces/*.json` |
| Validation tests | `tests/test_week4.py` |
| Test log (13/13 pass) | `logs/week04_tests.log` |

Results: 6 supported pairs across 4 dev cases, all with a distinguishing input; 64 of 70 candidates evaluated were rejected as
nondistinguishing (see trace). Unsupported alternatives labeled and excluded: dev-01-C, dev-02-C.

## Verification (Task B · P1-04B) — criterion: *Tests detect invalid or nondistinguishing examples*
| Check | Test | Result |
|---|---|---|
| Agreeing example rejected | `test_nondistinguishing_example_rejected`, `test_mutating_valid_counterexample_to_agreement_is_caught` | ✅ |
| Malformed examples rejected (5 kinds) | `test_invalid_examples_rejected` | ✅ |
| Every generated example valid & differing | `test_generator_finds_distinguishing_input_for_every_supported_pair` | ✅ |
| Unsupported alternatives labeled, never used | `test_unsupported_alternatives_*`, `test_bad_rule_marks_unsupported` | ✅ |
| Public examples leak no ambiguity | `test_public_examples_are_nondistinguishing` | ✅ |

**Criterion met.**

## AI assistance
Code, tests and alternative proposals drafted with AI; correctness checked by executing tests and reading every trace
by hand (e.g., dev-02: concurrent 10+30=40 ≤ 50 accept vs daily 10+20+30=60 > 50 reject ✔).

## Gaps / corrections
- Alternatives are recorded fixtures, not live model output (no API key). Same validator will apply to model output.
- Support check is excerpt-based only; an alternative with a real excerpt but an unwarranted rule still passes → owner review needed.
- Search space is fixed grids per template; no proof of minimality.
- Intended behavior still unconfirmed (carried from Week 3).

## Next (Week 5)
Decision capture + seed export using these counterexamples; obtain API key and owner confirmation.
