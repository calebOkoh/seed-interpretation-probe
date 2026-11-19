# Case schema (Week 3 · P1-03A)

| Field | Type | Notes |
|---|---|---|
| `case_id` | str | `dev-NN` or `final-NN` |
| `version` | semver | bumped on any seed text change; interpretations pin `seed_version` |
| `split` | `development` \| `final_evaluation` | fixed 4 / 8 |
| `title`, `seed_text` | str | seed passage given to tools |
| `domain` | obj | `resources`, `today` (dev only) |
| `intended_behavior` | obj | `status` (`unconfirmed`/`confirmed`), `confirmed_by`; filled **only** by intent owner |
| `public_examples` | path | examples all interpretations agree on |
