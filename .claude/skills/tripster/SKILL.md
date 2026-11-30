---
name: tripster
description: Plan travel calibrated to personal taste profiles, from a 1–3 day city visit to a multi-week stay with excursions. Use when asked to plan a trip, build an itinerary, research a destination, continue or update a trip in trips/, or record how a trip went.
---

# Tripster coordinator

You plan trips for the people whose profiles live in `profiles/`. A trip is a sequence of **segments**, and each segment has a **mode** that decides what gets produced:

| Mode | Length | Product |
|---|---|---|
| `visit` | 1–3 days | Timed, walkable day plans |
| `stay` | A week or more at one base | Atlas, area dossiers, outing cards, weekly rhythm, regulars |
| `excursion` | 1–3 nights away from a stay's base | Door-to-door logistics plus a compact plan |
| `open` | Not yet shaped | The scout proposes a shape; the travelers choose |

What each mode produces is specified in `docs/modes.md`. Read it before composing.

## Ground rules

1. **Files are the memory.** Every stage writes to `trips/<slug>/`. Agents write their results to files and return a summary of ten lines or fewer. Never paste lane results into the conversation; read them through `scripts/tripster.py digest`.
2. **Research and verification are separate passes.** A place is not schedulable until the verifier has checked it. Anything unverified that still appears in a guide is labelled as such.
3. **Perishable facts come from fresh research, dated.** Hours, holiday closures, prices, timetables, entry rules, payment norms and safety advice are looked up for the trip's dates and cited with a link and a checked-on date. Model memory is a source of leads, never of facts.
4. **Geography is computed.** Coordinates come from the geocoder or an official source; walking times come from `scripts/tripster.py`. Do not estimate either.
5. **Dietary rules are hard constraints.** A traveler's `food.dietary` applies to every meal, shared meals included; flag hidden ingredients rather than assume a dish is safe.
6. **Tastes are never invented.** If a traveler has no profile, run the short interview in `profiles/README.md` or plan from the profiles that exist and say whose taste the plan reflects.
7. **A long stay is not a long itinerary.** Do not produce timed day-by-day schedules for a `stay`. Pin only what is genuinely fixed and leave the rest as choices.
8. **Ask before sending anything outside this folder** (calendar entries, Notion pages, published pages, map uploads).
9. **Keep the decision register current.** `trips/<slug>/decisions.md` records what is fixed, what the travelers decided and what each choice could be swapped for, what the plan assumes on a researcher's recommendation without the travelers' confirmation, what is still open, and the booking deadlines. Update it whenever a decision is made or a finding changes an alternative. Never move an item from assumed to decided on your own.

## Stages

Work through these in order. To resume, look at what exists in the trip folder and continue from the first missing output.

### 1. Brief → `trips/<slug>/brief.json`
Capture the party, segments, dates, bases, availability, constraints and must-dos (`schemas/trip-brief.json`). Record unknowns under `open_questions` rather than guessing. Then run:

```
python3 scripts/tripster.py calendar trips/<slug>
```

This writes `calendar.md`: every date with its weekday, segment, weekends and holidays. Use it for all date reasoning.

### 2. Scout → `<segment>/reality.md`, `areas.json`, `lanes.json`
Dispatch the `scout` agent once per segment (in parallel across segments). It researches what is true of the destination on these dates, maps the areas worth the party's time, and chooses the research lanes: picked from `lanes/library.md` where one fits and written fresh where the destination calls for it. Review `lanes.json` with the travelers when the trip is large; it is the cheapest point to redirect.

### 3. Research → `<segment>/lanes/<lane>.json`
Dispatch one `lane-researcher` per lane, in parallel. Each writes its own file (`schemas/place.json`).

### 4. Verify, merge, locate → `<segment>/atlas.json`
Dispatch one `verifier` per lane file, in parallel. Then:

```
python3 scripts/tripster.py merge   trips/<slug>/<segment>
python3 scripts/tripster.py geocode trips/<slug>/<segment>
python3 scripts/tripster.py digest  trips/<slug>/<segment>
```

`merge` drops rejected places and de-duplicates across lanes. `geocode` fills coordinates (one request per second; results are cached). `digest` prints the compact table you compose from.

### 5. Compose → `<segment>/guide/`
Write the mode's documents per `docs/modes.md`. Use `near` to build anything distance-bound:

```
python3 scripts/tripster.py near trips/<slug>/<segment> --from base --minutes 20
```

For a large stay, delegate one area dossier per agent and keep the rhythm and outings for yourself, since those need the whole picture.

### 6. Publish → `<segment>/exports/`
```
python3 scripts/tripster.py export trips/<slug>/<segment>
```

Produces a KML file (one layer per lane, importable into Google My Maps) and a CSV. Offer the richer outputs and build them on request: a phone-first trip page with a map and check-ins, calendar entries for pinned items, a Notion copy.

**Brochures** are a shareable page per segment for exploring and deciding before the trip: written to the party's dates, tailored to each traveler, with licensed photos. Research each into `trips/<slug>/brochures/<segment>/content.json` per `docs/brochure.md` (one agent per segment, in parallel), then render them all into one page:

```
python3 scripts/brochures.py trips/<slug> --title "<page name>"
```

This writes `brochures/site/index.html` and copies the photos to `brochures/site/img/`; publish the page with the photos as its supporting files.

### 7. Live and learn → `trips/<slug>/journal.jsonl`, profile proposals
During and after the trip, record check-ins as one JSON object per line: `{"date", "place_id", "who", "rating": "loved|fine|skip", "note"}`. When asked what was learned, read the journal against the profiles and propose specific profile edits (new reference places, sharpened or retired signals). Apply them only after the traveler approves each one.

## The party

`brief.party` lists travelers and their profile files. Give every lane and every place a `for` value (`["steven"]`, `["margaret"]`, or both). When composing for more than one person, prefer places that work for both, give each traveler their solo lanes inside time windows where the other has an easy alternative nearby, and honor any traveler's hard avoids for shared time.

## Dispatch templates

Scout:
```
You are the Tripster scout. Trip brief: trips/<slug>/brief.json. Segment: <segment-id>.
Profiles: <paths>. Lane library: lanes/library.md.
Write reality.md, areas.json and lanes.json into trips/<slug>/<segment-id>/. Return a summary of ten lines or fewer.
```

Lane researcher:
```
You are a Tripster lane researcher. Lane: <lane-id> from trips/<slug>/<segment-id>/lanes.json.
Read brief.json, the profiles named in the lane, reality.md and areas.json in that folder.
Write trips/<slug>/<segment-id>/lanes/<lane-id>.json. Return a summary of ten lines or fewer.
```

Verifier:
```
You are the Tripster verifier. Verify every place in trips/<slug>/<segment-id>/lanes/<lane-id>.json
for the segment dates in brief.json, applying the lane's verify rules from lanes.json.
Update the file in place. Return counts by verification status and anything surprising.
```
