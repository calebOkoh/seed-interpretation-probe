# Prompt log

Every prompt this project runs is a file here. Nothing is sent to a model that is not in this tree.

| Path | Contents |
|---|---|
| `shared/` | Prompts used across more than one week: the handbook's mandatory shared instruction, the probe system prompt and interpretation template, the intent-owner surrogate persona, the coding-agent build prompt |
| `weekNN/` | The prompts for that week only, including the handbook's `P1-NNA` (Task A) and `P1-NNB` (Task B) prompts exactly as run |
| `../logs/prompt_runs/` | One JSON record per executed call: the exact rendered prompt, the response, backend, model, token usage, cost and `request_id` |

`sip/prompts.py` loads these files at run time and resolves `{placeholder}` values, so the text in
this directory is the text that was sent. Each record in `logs/prompt_runs/` is named
`<tag>-<digest>.json`, where the digest is the hash of the full request — the same digest appears in
the `provenance` stamp of every artifact built from that call, and the factory's review stage
refuses to commit an artifact whose digest has no matching record.

Prompt templates are hashed into the Week 8 freeze manifest. After the freeze, changing a prompt
changes its digest and therefore invalidates the runs that cite it.
