# Fact matrix — development cases (Week 3)

Intended behavior is **not** filled in: it must come from the intent owner.

| Case | Stated facts | Unspecified (ambiguity) | Duplicate intent? |
|---|---|---|---|
| dev-01 | per-room, reject on overlap | endpoint touching counts as overlap? | no |
| dev-02 | limit 50, slots 08:00–22:00 | concurrent vs daily total | no |
| dev-03 | 2 rooms, 15-min gap | gap per room vs across studio | no (buffer ≠ adjacency in dev-01) |
| dev-04 | 30-day window, multi-day allowed | anchor start vs end; day 30 inclusive | no |
