# Week 4 trace report: seed passage → alternatives → differing outputs

## dev-01 (seed v1.0.0)

> Meeting rooms are booked in time slots. A new booking is rejected if it overlaps an existing booking for the same room.

**Ambiguity:** Does a new booking that merely touches an existing booking for the same room at its boundary (one ends exactly when the other begins) count as an overlap and get rejected?

- **dev-01-A** Back-to-back bookings are allowed: a booking ending exactly when another starts does not overlap — excerpt: "Meeting rooms are booked in time slots" — `interval_overlap {"mode": "half_open", "buffer_min": 0, "scope": "per_resource"}` — SUPPORTED
- **dev-01-B** Back-to-back bookings are rejected: sharing a boundary instant counts as overlapping — excerpt: "it overlaps an existing booking for the same room" — `interval_overlap {"mode": "closed", "buffer_min": 0, "scope": "per_resource"}` — SUPPORTED

- dev-01-A vs dev-01-B: existing [R1 day 0 10:00-11:00 party 1], request [R1 day 0 09:00-10:00 party 1] ⇒ dev-01-A → accept, dev-01-B → reject (candidate #2, 1 nondistinguishing rejected)

## dev-02 (seed v1.0.0)

> The Lakeside Hall holds at most 50 guests. Groups may book any time slot between 08:00 and 22:00.

**Ambiguity:** Does the 50-guest limit cap how many guests are in the hall at the same moment, or the total number of guests booked into the hall across the whole day?

- **dev-02-A** The limit is a same-moment occupancy cap: at most 50 guests may be present in the hall at any instant, so two non-overlapping bookings of 30 each on one day are both allowed — excerpt: "The Lakeside Hall holds at most 50 guests." — `capacity {"limit": 50, "aggregation": "peak_concurrent", "comparison": "le"}` — SUPPORTED
- **dev-02-B** The limit is a daily booking total: at most 50 guests may be booked into the hall per day across all slots, so two non-overlapping bookings of 30 each on one day cannot both be accepted — excerpt: "Groups may book any time slot between 08:00 and 22:00." — `capacity {"limit": 50, "aggregation": "daily_total", "comparison": "le"}` — SUPPORTED

- dev-02-A vs dev-02-B: existing [HALL day 0 09:00-10:00 party 10; HALL day 0 14:00-15:00 party 20], request [HALL day 0 09:30-10:30 party 30] ⇒ dev-02-A → accept, dev-02-B → reject (candidate #12, 11 nondistinguishing rejected)

## dev-03 (seed v1.0.0)

> The studio has two recording rooms, A and B. The cleaning crew needs 15 minutes between bookings.

**Ambiguity:** Does the 15-minute cleaning gap have to be respected separately within each room, or studio-wide between any two bookings regardless of room?

- **dev-03-A** The 15-minute gap applies within each room separately, so rooms A and B can be cleaned independently — excerpt: "two recording rooms, A and B" — `interval_overlap {"mode": "half_open", "buffer_min": 15, "scope": "per_resource"}` — SUPPORTED
- **dev-03-B** One crew serves the whole studio, so the 15-minute gap applies between any two bookings in either room — excerpt: "The cleaning crew needs 15 minutes between bookings." — `interval_overlap {"mode": "half_open", "buffer_min": 15, "scope": "global"}` — SUPPORTED

- dev-03-A vs dev-03-B: existing [A day 0 10:00-11:00 party 1], request [B day 0 09:00-10:00 party 1] ⇒ dev-03-A → accept, dev-03-B → reject (candidate #28, 27 nondistinguishing rejected)

## dev-04 (seed v1.0.0)

> Desks can be reserved up to 30 days in advance. Reservations may span multiple days.

**Ambiguity:** For a reservation that spans multiple days, is the 30-day advance limit measured to the reservation's first day or to its last day (and is a booking landing exactly 30 days out allowed)?

- **dev-04-A** The window is measured to the reservation's first day, so a multi-day stay may extend past day 30 — excerpt: "Desks can be reserved up to 30 days in advance." — `advance_window {"max_days": 30, "anchor": "start", "inclusive": true}` — SUPPORTED
- **dev-04-B** The window is measured to the reservation's last day, so the whole span must fall inside 30 days — excerpt: "Reservations may span multiple days." — `advance_window {"max_days": 30, "anchor": "end", "inclusive": true}` — SUPPORTED
- **dev-04-C** The window is measured to the first day but 30 days out is itself beyond the limit (strictly fewer than 30 days ahead) — excerpt: "up to 30 days in advance" — `advance_window {"max_days": 30, "anchor": "start", "inclusive": false}` — SUPPORTED

- dev-04-A vs dev-04-B: existing [none], request [D1 day 26-31 09:00-17:00 party 1] ⇒ dev-04-A → accept, dev-04-B → reject (candidate #5, 4 nondistinguishing rejected)
- dev-04-A vs dev-04-C: existing [none], request [D1 day 30 09:00-17:00 party 1] ⇒ dev-04-A → accept, dev-04-C → reject (candidate #21, 20 nondistinguishing rejected)
- dev-04-B vs dev-04-C: existing [none], request [D1 day 26-31 09:00-17:00 party 1] ⇒ dev-04-B → reject, dev-04-C → accept (candidate #5, 4 nondistinguishing rejected)
