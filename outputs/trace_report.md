# Week 4 trace report: seed passage → alternatives → differing outputs

## dev-01 (seed v1.0.0)

> Meeting rooms are booked in time slots. A new booking is rejected if it overlaps an existing booking for the same room.

**Ambiguity:** Does a booking that starts exactly when another ends 'overlap' it?

- **dev-01-A** Half-open slots: touching bookings do not overlap — excerpt: "overlaps an existing booking for the same room" — `interval_overlap {"mode": "half_open", "buffer_min": 0, "scope": "per_resource"}` — SUPPORTED
- **dev-01-B** Closed slots: touching bookings overlap — excerpt: "overlaps an existing booking for the same room" — `interval_overlap {"mode": "closed", "buffer_min": 0, "scope": "per_resource"}` — SUPPORTED
- **dev-01-C** Overlap checked across all rooms — excerpt: "rejected if it overlaps any booking in the building" — `interval_overlap {"mode": "half_open", "buffer_min": 0, "scope": "global"}` — UNSUPPORTED (source excerpt not found in seed text)

- dev-01-A vs dev-01-B: existing [R1 day 0 10:00-11:00 party 1], request [R1 day 0 09:00-10:00 party 1] ⇒ dev-01-A → accept, dev-01-B → reject (candidate #2, 1 nondistinguishing rejected)

## dev-02 (seed v1.0.0)

> The Lakeside Hall holds at most 50 guests. Groups may book any time slot between 08:00 and 22:00.

**Ambiguity:** Is the 50-guest limit on guests present at the same time, or on all guests across the day?

- **dev-02-A** Limit on concurrent guests — excerpt: "holds at most 50 guests" — `capacity {"limit": 50, "aggregation": "peak_concurrent", "comparison": "le"}` — SUPPORTED
- **dev-02-B** Limit on total guests per day — excerpt: "holds at most 50 guests" — `capacity {"limit": 50, "aggregation": "daily_total", "comparison": "le"}` — SUPPORTED
- **dev-02-C** Strictly fewer than 50 guests — excerpt: "fewer than 50 guests" — `capacity {"limit": 50, "aggregation": "peak_concurrent", "comparison": "lt"}` — UNSUPPORTED (source excerpt not found in seed text)

- dev-02-A vs dev-02-B: existing [HALL day 0 09:00-10:00 party 10; HALL day 0 14:00-15:00 party 20], request [HALL day 0 09:30-10:30 party 30] ⇒ dev-02-A → accept, dev-02-B → reject (candidate #12, 11 nondistinguishing rejected)

## dev-03 (seed v1.0.0)

> The studio has two recording rooms, A and B. The cleaning crew needs 15 minutes between bookings.

**Ambiguity:** Does the 15-minute gap apply per room, or across the studio (one shared crew)?

- **dev-03-A** Gap per room — excerpt: "needs 15 minutes between bookings" — `interval_overlap {"mode": "half_open", "buffer_min": 15, "scope": "per_resource"}` — SUPPORTED
- **dev-03-B** Gap across both rooms (shared crew) — excerpt: "The cleaning crew needs 15 minutes between bookings" — `interval_overlap {"mode": "half_open", "buffer_min": 15, "scope": "global"}` — SUPPORTED

- dev-03-A vs dev-03-B: existing [A day 0 10:00-11:00 party 1], request [B day 0 09:00-10:00 party 1] ⇒ dev-03-A → accept, dev-03-B → reject (candidate #28, 27 nondistinguishing rejected)

## dev-04 (seed v1.0.0)

> Desks can be reserved up to 30 days in advance. Reservations may span multiple days.

**Ambiguity:** Is the 30-day window measured to the start or the end of a multi-day reservation, and is day 30 included?

- **dev-04-A** Start day within 30 days (inclusive) — excerpt: "up to 30 days in advance" — `advance_window {"max_days": 30, "anchor": "start", "inclusive": true}` — SUPPORTED
- **dev-04-B** Whole reservation within 30 days (inclusive) — excerpt: "Reservations may span multiple days" — `advance_window {"max_days": 30, "anchor": "end", "inclusive": true}` — SUPPORTED
- **dev-04-C** Start day strictly before day 30 — excerpt: "up to 30 days in advance" — `advance_window {"max_days": 30, "anchor": "start", "inclusive": false}` — SUPPORTED

- dev-04-A vs dev-04-B: existing [none], request [D1 day 29-31 09:00-17:00 party 1] ⇒ dev-04-A → accept, dev-04-B → reject (candidate #9, 8 nondistinguishing rejected)
- dev-04-A vs dev-04-C: existing [none], request [D1 day 30 09:00-17:00 party 1] ⇒ dev-04-A → accept, dev-04-C → reject (candidate #10, 9 nondistinguishing rejected)
- dev-04-B vs dev-04-C: existing [none], request [D1 day 29-31 09:00-17:00 party 1] ⇒ dev-04-B → reject, dev-04-C → accept (candidate #9, 8 nondistinguishing rejected)
