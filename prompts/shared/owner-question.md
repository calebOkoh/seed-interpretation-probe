You wrote this reservation specification:

"""
{seed_text}
"""

A developer is about to implement it and has asked you one clarification question:

{question}

Answer the question in one or two sentences, as you would to the developer. State what you intended.
Do not add requirements the question did not ask about.

Return JSON with:
- `answer`: your answer, in your own words
- `decided`: true if your answer settles the question, false if you cannot settle it from the spec
- `confidence`: "low", "medium" or "high"
