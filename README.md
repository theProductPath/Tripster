# Tripster

A travel planner built on Claude agents and calibrated to personal taste profiles. You describe what you love; Tripster researches a destination for places that share that character, verifies them, and composes a guide shaped to the kind of trip you are taking.

Version 2 plans more than short visits. A trip is a sequence of **segments**, each with a **mode**:

| Mode | Length | What you get |
|---|---|---|
| `visit` | 1–3 days | Timed, walkable day plans with alternates |
| `stay` | A week or more at one base | A verified atlas of places, area dossiers, outing cards sized to your free time, a weekly rhythm, and candidates for your regular spots |
| `excursion` | 1–3 nights away from a stay | Door-to-door logistics and a compact plan |
| `open` | Not yet shaped | Two or three ways to structure it, to choose from |

A month in one city with weekend trips and a second country afterwards is one trip with several segments.

## How it works

1. **Brief.** Party, segments, dates, bases, and when you are actually free.
2. **Scout.** One agent per segment establishes what is true on your dates (closures, season, payment, transit), maps the areas that fit, and chooses the research lanes for this destination.
3. **Research.** One agent per lane, in parallel, each writing candidates to its own file.
4. **Verify and locate.** A separate agent checks every candidate (exists, open on your dates, is what it claims). A script merges the lanes into an atlas and geocodes it.
5. **Compose.** The guide for each segment's mode, with walking times computed from real coordinates.
6. **Publish.** A KML map (one layer per lane, importable into Google My Maps) and a CSV. Richer outputs on request.
7. **Live and learn.** Check-ins during the trip become proposed edits to your profile, applied only with your approval.

Lanes are chosen per destination, not fixed. `lanes/library.md` holds reusable ones (coffee, vintage, books, markets, trails and so on); the scout adds whatever the destination calls for.

## Quickstart

Requires Claude Code and Python 3.9 or later. No packages to install.

1. Create a profile: copy `profiles/_template.json` to `profiles/<you>.json` and fill it in. See `profiles/README.md`.
2. From this folder, ask Claude to plan a trip:

   > Plan two days in Lisbon for me, medium pace.

   > Plan a month in Mexico City for two of us. We work weekdays and can get out for a few hours most afternoons.

   The `tripster` skill in `.claude/skills/` runs the stages and writes everything to `trips/<slug>/`.

To see the scripts work without planning anything:

```
python3 scripts/tripster.py calendar examples/demo-trip
python3 scripts/tripster.py merge    examples/demo-trip/lisbon
python3 scripts/tripster.py geocode  examples/demo-trip/lisbon
python3 scripts/tripster.py near     examples/demo-trip/lisbon --from base --minutes 25
python3 scripts/tripster.py export   examples/demo-trip/lisbon --all
```

## Layout

```
Tripster/
├── .claude/
│   ├── skills/tripster/SKILL.md   # The coordinator: stages and rules
│   └── agents/                    # scout, lane-researcher, verifier
├── docs/modes.md                  # What each mode produces
├── lanes/library.md               # Reusable research lanes
├── schemas/                       # trip-brief.json, place.json
├── scripts/tripster.py            # calendar, merge, geocode, digest, near, export
├── profiles/                      # One file per traveler (local, except the template)
├── examples/demo-trip/            # Small fixture for the scripts
└── trips/                         # Your trips (local)
    └── <slug>/
        ├── brief.json
        ├── calendar.md
        ├── journal.jsonl
        └── <segment>/
            ├── reality.md, areas.json, lanes.json
            ├── lanes/<lane>.json
            ├── atlas.json
            ├── guide/
            └── exports/
```

## Your data stays local

`.gitignore` excludes `profiles/*.json` (except the template) and `trips/`. Geocoding sends place addresses, and nothing else, to OpenStreetMap's Nominatim service at one request per second.

## What changed from version 1

Version 1 (tag or branch `main` before this release) ran eight fixed category agents and produced a timed day-by-day itinerary. It suited one-to-three-day city visits.

- **Modes.** Stays and excursions are planned as what they are, not as long itineraries.
- **Lanes replace fixed agents.** Three generic agents (scout, lane researcher, verifier) replace nine category-specific ones, so a mountain weekend or a craft tradition gets its own lane.
- **Verification is its own pass.** Research no longer grades itself.
- **Geography is computed.** Coordinates come from a geocoder and walking times from a script, not from model memory.
- **Agents write files.** Results never pass through the coordinator's context, so research runs in parallel.
- **Parties.** More than one traveler, each with a profile.
- **Local files first.** Notion is no longer required for anything.
- **A learning loop.** Check-ins feed proposed profile edits.
