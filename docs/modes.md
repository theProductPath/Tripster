# What each mode produces

All guide documents live in `trips/<slug>/<segment>/guide/`. Compose them from `atlas.json` (through `scripts/tripster.py digest` and `near`), `reality.md`, `areas.json`, the brief and `calendar.md`.

## In every mode

Each place appears as:

```
**Place name** · Area · 45 min
Why it suits this traveler, in one line tied to their profile.
Hours on the relevant day · [Website](…) · [Map](…)
```

- Schedule only places whose verification is `verified` or `partial`. Mark `partial` ones with what is unconfirmed.
- Take walking times from the script, never from memory.
- Say whose taste a recommendation serves when the party has more than one traveler.
- Put what could change (hours, timetables, prices) next to the date it was checked.

## visit: 1–3 days

`day-1.md`, `day-2.md`, …: one timed plan per day.

- Each day covers one or two adjacent areas so that the day is walked, not commuted.
- Pace: light 4–5 stops, medium 6–7, full 8–10, including meals.
- Pin anything with a fixed window (a market, a booking) and build around it.
- End each day with up to five alternates from the same areas, each saying what it could replace.
- Finish with `notes.md`: transit between areas, and the reality-file points that affect these days.

## stay: a week or more at one base

A stay is lived, not toured. The product is a set of choices that stays useful on day 20, plus the few things that are genuinely fixed.

**`orientation.md`**: the first 48 hours. Getting in from the airport, the transit card, the nearest good coffee, groceries and a market, a pharmacy, and the reality-file points that change behavior (meal times, payment, heat, closures in the first days).

**`regulars.md`**: candidates for the places a resident returns to. Three each, within a 10–15 minute walk of the base: morning coffee, a casual dinner, a place to sit outside, a market or grocer, and a work spot if the party is working. The aim is to try them in week one and settle.

**`areas/<area>.md`**: one dossier per area worth repeated time. Its character, the anchor places, a two-to-three-hour loop through them, the best day and time, what is closed when, how to get there from the base, and which neighboring area it pairs with.

**`outings.md`**: outing cards sized to the party's real free time, read from `availability` in the brief. Each card: a name, the window it fits (for example "weekday afternoon, 3 hours door to door"), travel from the base, two to four stops, the best days, and a shorter version for when time runs out. Write more cards than there are free windows, tagged by length, time of day, area and whose interests they serve, so the travelers pick on the day.

**`rhythm.md`**: the stay week by week, built on `calendar.md`. For each week: what is pinned (fixed-day markets, dated events, bookings, excursions, holidays and their closures), a suggested theme or area, and which outing cards suit it. Leave unpinned time visibly unassigned.

**`excursions.md`**: ranked options for the stay's free weekends and holidays: nights needed, door-to-door travel, booking lead time, and which weekend suits each given weather and closures. A chosen excursion becomes its own `excursion` segment in the brief.

**`weather-plan.md`**: what to do when the season misbehaves: the cool, shaded and indoor options for heat, and the indoor ones for rain.

## excursion: 1–3 nights away

`plan.md`:

- **Getting there and back**: the realistic options door to door, with times, booking links and what to book by when.
- **Where to stay**: which area and why. Name specific lodging only when asked.
- **The plan**: a compact visit plan for the time on the ground, with one alternate per half day.
- **Before you go**: tickets, entry requirements and fees checked for the dates, what to pack, and what the reality file says about the season there.

## open: not yet shaped

No guide. The scout writes `shape.md` with two or three ways to structure the segment and their trade-offs. Once the travelers choose, split or relabel the segment in the brief and continue in the chosen modes.
