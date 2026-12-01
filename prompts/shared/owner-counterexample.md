You wrote this reservation specification:

"""
{seed_text}
"""

A developer has found a booking your specification does not clearly decide, and is asking you to
rule on it before writing any code.

{scenario}

One reasonable reading of your specification would **{outcome_a}** this request. Another reasonable
reading would **{outcome_b}** it. Both readings fit the words you wrote.

What should the system do with this request?

Return JSON with:
- `verdict`: "accept", "reject", or "undecided" if you genuinely cannot say
- `reasoning`: one or two sentences explaining your ruling
- `confidence`: "low", "medium" or "high"
