# Week 6 — Prototype software (D2 package and demo deferred)

**Dates:** Sun Nov 29 – Sat Dec 5, 2026 · Phase: Prototype (Week 6 of 13)
**Branch:** `fresh/week6` (based on `fresh/week5`)
**Scope note:** by owner instruction, the D2 submission package, presentation materials and
the 8–10 minute demonstration are **out of scope** for now. This week covers the software
the Week 6 row calls for and nothing else.

## Requirements covered (P1 13 Week Plan, Week 6)

- Runnable tool and tests.
- Demonstrate a valid example and a rejected example.
- Versioned pilot fixtures and actual results.
- Preliminary cost and clarification findings, distinguished from final results.

Deferred by instruction: D2 packaging, protocol document, demonstration materials.

## Work done

| # | Item | Evidence | Commit |
|---|---|---|---|
| 1 | Knob inference from reading text; equivalent readings now genuinely rejected; fixture case | `sip/interpret.py`, `cases/development/REJECT-01.json`, 2 new tests | `4fb61b4` |
| 2 | Single entry point: `--status`, `--examples`, `--pilot`, `--findings`, `--all` | `start.py`, `artifacts/week06/` | `a78371c` |

## Verification

```
$ python3 -m unittest discover -s tests -t .
Ran 13 tests in 0.034s
OK

$ python3 start.py --examples
valid    : DEV-01 submitted 1440 minutes before start; threshold 24h -> a=free b=fee
rejected : REJECT-01 reason=identical_interpretations

$ python3 start.py --status
seed-interpretation-probe 0.6.0 · 4 development cases · 8 final public cases
All checks passed: fixed 4/8 split, schema valid, no public leakage.
```

- **Runnable tool — MET.** `python3 start.py --all` runs status, examples, pilot and findings
  end to end, exit 0.
- **Valid and rejected example — MET.** Both are committed artifacts in
  `artifacts/week06/examples.json`, not merely unit assertions. The rejection is now earned:
  `infer_knob` reads the binding out of each plain-English reading, so two readings that say
  the same thing in different words bind the same knob and are rejected as
  `identical_interpretations`.
- **Versioned fixtures and results — MET.** Artifacts carry `tool_version: 0.6.0`; cases
  carry `version` and sha256 digests in `cases/MANIFEST.json`.
- **Preliminary findings — MET and labelled.** `artifacts/week06/preliminary_findings.json`
  opens with "PRELIMINARY — pilot results on 4 development cases with simulated owner
  answers. Not final results." Clarification stage cost is **0 model calls** (offline);
  projected cost for 48 builds is carried from the Week 2 timing check, and the file lists
  what is not yet measured.

## Decisions

- A transient `Cannot allocate memory` error appeared once during a run (1 GB container) and
  did not recur; recorded here rather than hidden. Re-runs are clean.
- `REJECT-01` is a fixture, excluded from the `DEV-*` case set and therefore from the fixed
  4/8 split, which the manifest still verifies.

## Open items

Unchanged: six `owner_pending` facts, question limit of 3, DEV-01 / FINAL-02 overlap,
instructor confirmation. Plus: D2 package, protocol and demo, deferred by instruction.

## Next actions

Week 7 (`fresh/week7`): controlled runner — fresh contexts, fixed build limits, resettable
workspace, identical public development feedback across all three conditions, integration
tests and a missing-controls list.
