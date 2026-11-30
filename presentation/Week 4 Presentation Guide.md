# Week 4 Presentation: Speaker Guide

A plain-English guide to keep beside you while presenting. There is one section per slide, and each one has
**what to say**, **terms explained** and **if asked**.

---

## Slide 1: Week 4 Deliverable Presentation

**Say:** "This is my Week 4 checkpoint for the Seed Interpretation Probe. We are in the Prototype phase, and this
week was about building the part that finds ambiguity in written rules and proves it with examples."

**Terms**
- **Seed:** the short written description of what software should do, given to an AI coding agent as its starting
  point. Example: *"A new booking is rejected if it overlaps an existing booking for the same room."*
- **Probe:** the tool checks the seed for spots where it could be read more than one way.

---

## Slide 2: What the Work Is

**Say:** "Plain-language rules often have two reasonable readings. A coding agent quietly picks one. My tool finds
those spots and builds a concrete test booking where the two readings give different answers, so the rule's owner
can decide which one they meant *before* any code is built."

**The overlapping-booking example (the motivating example)**
- Rule: *"A new booking is rejected if it overlaps an existing booking for the same room."*
- Room R1 is booked **10:00–11:00**. Someone asks for **09:00–10:00**.
- Do they "overlap"? They touch at exactly 10:00.
  - **Reading A (they don't overlap):** one ends at 10:00 and the next starts at 10:00, so the room is never
    double-booked. **Accept.**
  - **Reading B (they do overlap):** both include the moment 10:00. **Reject.**
- Both readings are reasonable, and the rule doesn't say which one is right. That is the ambiguity.
- Technical names, if they come up: Reading A is a **half-open** interval (includes the start, excludes the end).
  Reading B is a **closed** interval (includes both ends).

**Research question in plain words:** "If I *show* the owner a concrete example like the one above, do they
clarify better, and does the agent then build the right thing more often, than if I just *ask* them a question
like 'Do back-to-back bookings count as overlapping?'"

---

## Slide 3: Previous Weeks: Deliverable Highlights

### Week 1: Frame the Study
- Reproduced the overlapping-booking example above.
- Wrote the research question and a **fixed scope**: only reservation rules about dates, time intervals and
  capacity. No screenshots and no general requirements tool.
- Set up the working environment (Python, Git, a test runner).

### Week 2: D1 Execution Plan
**The three seed conditions** are the three versions of each rule the coding agent can be given:

| Condition | What the agent gets | Plain meaning |
|---|---|---|
| **Original** | The rule as written | No clarification at all; the "do nothing" case |
| **Question-only** (baseline) | Rule + the owner's answers to ordinary questions | Today's normal practice: ask "what did you mean?" |
| **Counterexample** | Rule + the owner's decisions on concrete examples | My method: "here are two outcomes, which is right?" |

- **Question limits:** both clarification conditions get the same budget of at most **3 owner interactions** and
  **10 minutes per spec**, so neither method gets an unfair advantage.
- **48 builds:** 8 final specs × 3 conditions × 2 fresh starts = 48 agent builds. Each one is built twice so a single
  lucky or unlucky run doesn't decide the result.
- **Metrics:** how often the built software passes hidden tests (success), how much owner time and how many
  interactions it took (effort), and how many ambiguities got resolved (quality).

### Week 3: Specifications
**"12 versioned reservation specs"** means 12 short written booking rules, each with a version number (v1.0.0).
- **Versioned:** if a rule's wording ever changes, its version number goes up. Anything built from the old wording
  is automatically flagged as out of date, so I can't quietly mix up old and new rules.
- **4 development specs** are used to build and tune the tool:
  1. Meeting-room overlap (the motivating example)
  2. *"The Lakeside Hall holds at most 50 guests."*
  3. *"The studio has two recording rooms, A and B. The cleaning crew needs 15 minutes between bookings."*
  4. *"Desks can be reserved up to 30 days in advance. Reservations may span multiple days."*
- **8 protected final specs** are kept hidden and used only for the final comparison in Week 9: parking, restaurant
  tables, gym class cap, hotel stays, camera loans, 48-hour notice for a conference room, tennis bookings per week,
  and clinic appointments per hour. **Protected** means no tool or agent sees them until the final run, so I can't
  tune the tool to them, which would be cheating.
- **Case schema:** the standard form every spec is written in (ID, version, rule text, rooms, intended behavior and
  whether the owner has confirmed it).
- **Fact matrix:** a table listing what each rule *does* say and what it *leaves unclear*.
- **Public examples:** obvious cases that every reading agrees on, for example "10:30–11:30 into a 10:00–11:00
  booking is rejected." These are safe to show the agent because they don't give away the answer to the ambiguity.

---

## Slide 4: Week 4: Expected Deliverable

**Say:** "The Week 4 prompt asked for three things: a structured way to record the different readings, a generator
that finds a booking where the readings disagree, and tests proving that bad examples get rejected."

**Terms**
- **Interpretation schema:** a fixed format for writing down one possible reading of a rule (see slide 5 for a real
  one).
- **Rule templates:** the three kinds of rule the tool can actually *run*:
  - **Interval / overlap:** do two time slots clash? Settings are touching counts or not, an optional gap in
    minutes, and per room or building-wide.
  - **Capacity:** are there too many people? Settings are the limit, "at the same time" vs "all day", and
    "at most" vs "fewer than".
  - **Advance window:** how far ahead can you book? Settings are the number of days, measured to the start or the
    end of the stay, and whether the last day counts.
- **Trace:** a step-by-step record going from the original sentence, to the readings, to the test booking, to the
  two different results.
- **Unsupported alternative:** a reading that isn't backed by the actual words of the rule. It gets labeled and
  thrown out.
- **Completion criterion:** *"Tests detect invalid or nondistinguishing examples."*
  - **Invalid example:** a broken test booking, for example an unknown room, an end time before the start time,
    zero guests, or a date in the past.
  - **Nondistinguishing example:** a booking both readings handle the same way. It proves nothing, so it is rejected.

---

## Slide 5: Work Done: From Rule Text to Test Booking

**The 5 steps in plain words**
1. **Seed passage:** start with the rule sentence.
2. **Alternative readings:** write down each reasonable reading, each tied to an **exact quote** from the rule.
3. **Rule interpreter:** turn each reading into something the computer can run (one of the three templates).
4. **Counterexample search:** try simple test bookings, simplest first, until one makes the readings disagree.
5. **Validation gate:** keep the example only if it is well-formed *and* the readings really do disagree.

**A real interpretation schema entry (the hall-capacity rule)**

Rule: *"The Lakeside Hall holds at most 50 guests."*

| Reading | Quote it relies on | Runnable rule | Status |
|---|---|---|---|
| A: limit is on people **at the same time** | "holds at most 50 guests" | capacity, 50, at the same time, at most | Supported |
| B: limit is on **total guests all day** | "holds at most 50 guests" | capacity, 50, all day, at most | Supported |
| C: must be **fewer than** 50 | "fewer than 50 guests" | capacity, 50, at the same time, fewer than | **Unsupported**: that quote isn't in the rule |

The other unsupported reading was on the room rule: "overlap checked across *all rooms*". It quoted *"any booking in
the building"*, which the rule never says.

**The numbers**
- **4** development cases were probed.
- **11** readings were written in total; **2** were automatically labeled unsupported and excluded.
- **6 / 6:** every pair of supported readings got a test booking that separates them. (The desk rule had 3 readings,
  so 3 pairs; the other rules had 1 pair each.)
- **13 / 13** automated tests pass.
- **64 of 70** candidate bookings were thrown out because both readings agreed on them. This shows the validation
  gate is doing real filtering.

---

## Slide 6: Findings: Bookings That Split the Readings

Walk through each row:

| Rule | Test booking | Reading A | Reading B |
|---|---|---|---|
| **Room overlap** | R1 booked 10:00–11:00; new request 09:00–10:00 | Touching isn't overlap → **accept** | Touching is overlap → **reject** |
| **Hall holds 50** | Groups of 10 (9:00–10:00) and 20 (14:00–15:00) booked; new group of 30 at 9:30–10:30 | At most 10 + 30 = 40 at once → **accept** | 10 + 20 + 30 = 60 for the day → **reject** |
| **15-min cleaning gap** | Room A booked 10:00–11:00; request Room B 09:00–10:00 | Gap is per room, different room → **accept** | One crew for both rooms, no 15-min gap → **reject** |
| **30 days in advance** | Desk from day 29 to day 31 | Start (day 29) is within 30 days → **accept** | End (day 31) is past 30 days → **reject** |

The desk rule had a third reading ("day 30 itself doesn't count"), separated by a booking on exactly day 30.

**Criterion met:** the tests confirm that agreeing examples and broken examples are both caught.

**Open gaps (be upfront about these)**
1. **Owner confirmation pending:** I haven't yet had the instructor (the intent owner) confirm what each rule was
   *meant* to do. Every case is marked "unconfirmed".
2. **No live model call yet:** the readings were written by hand in the exact format the AI model will use, because
   no API key was available. The same checks will apply when the model produces them.
3. **Quote check is shallow:** the tool checks that a quote really appears in the rule, but not that it justifies the
   reading. Example: on the desk rule, Reading B quotes *"Reservations may span multiple days"*. That is a real
   quote, but it doesn't by itself say the window is measured to the end of the stay. A human still has to review
   that.

---

## Slide 7: Week 5 / Over Thanksgiving

**Say:** "Next week turns these examples into decisions and cleaner rules, then runs a small trial of both
clarification methods."

1. **Record decisions:** show the owner each test booking ("accept or reject?") and record the answer, without
   sneaking in any extra requirements they didn't actually state.
2. **Export revised seeds:** rewrite each rule to include only what the owner confirmed, plus public example
   bookings showing the expected result.
3. **Pilot both workflows:** on the 4 development rules, run the question-only method and the counterexample method,
   then compare:
   - what new facts each one added,
   - whether one got more help than the other (fairness),
   - unanswered questions,
   - any **leakage**, meaning hidden final-test information slipping into what the agent sees.

**Carry-overs:** owner confirmation of intended behavior, and a model API key for live runs.

**Done when:** the exported rules contain only decisions the owner actually confirmed.

---

## Quick answers to likely questions

- **Why only reservation rules?** It keeps the scope small and testable. Times, dates and capacities can be checked
  exactly, so "right" and "wrong" are unambiguous.
- **Why hide 8 specs?** So the final comparison is fair. If I tuned the tool on them, the results would be inflated.
- **Why build each spec twice?** AI agents vary from run to run, and two starts reduce the effect of luck.
- **What makes a counterexample "good"?** It is well-formed, it is as simple as possible, and the two readings give
  different answers on it.
- **Is the AI deciding what the rule means?** No. The tool only *surfaces* the choice. The owner decides, and nothing
  counts as confirmed until they do.
