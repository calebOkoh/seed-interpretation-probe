Extract the single most consequential ambiguity in this reservation specification and express each
plausible reading as an executable rule.

Case: {case_id} (seed version {seed_version})
Seed text, verbatim:
"""
{seed_text}
"""

Available rule templates and their permitted parameter values:
{templates}

Return JSON with:
- `ambiguity`: one sentence stating the question the seed leaves open.
- `alternatives`: 2 to 4 objects, each with
  - `id`: "{case_id}-A", "{case_id}-B", ... in order
  - `label`: a short plain-English statement of the reading
  - `source_excerpt`: a span copied character-for-character from the seed text above
  - `rule`: an object with "template" (one template name) and "params" (its values)
  - `rationale`: one sentence tying the excerpt to the rule

The readings must disagree on some input. Do not state which reading is intended.
