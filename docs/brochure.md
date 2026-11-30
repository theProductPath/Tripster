# Brochures

A brochure is a rich, shareable page for one segment of a trip, written for the people taking it on the dates they are taking it. It is for exploring and deciding, not for navigating on the day: it says what the place is like, what this party will love there, how their days could run, and what they still have to choose and book.

Each brochure is one folder: `trips/<slug>/brochures/<segment-id>/`, holding `content.json` and an `img/` folder. `scripts/brochures.py` renders all of a trip's brochures into one shareable page.

## Writing rules

- **Second person, on the schedule.** "You land at 08:50 on Friday and work from noon" — weekdays, dates and times from the brief, not "on day one".
- **Say who each thing is for.** Every place carries `for`: the party ids it suits. The reason names that person's stated priorities, never invented ones.
- **Honest status.** Every place, timetable and price carries `status`: `verified` (seen on its own site or an official source, for these dates or a standing schedule), `partial` (exists, but something that matters is unconfirmed, such as January hours), or `unverified`. Say what is unconfirmed in the text.
- **Decisions stay open.** Where the travelers have not chosen (car or bus, which flight), the day plan follows the current plan and `choices` sets out the alternatives with a recommendation. Never present an open choice as settled.
- **Plain and specific.** Short sentences, real names, real distances and times. No hype words, no "hidden gem", no em-dash asides, no exclamation marks.
- **Respect the avoids** in every traveler's profile, however famous the sight.
- **Respect dietary rules** in every profile (`food.dietary`). Never recommend a dish a traveler cannot eat as theirs; when a place is famous for it, say so and name what they can order. Flag hidden ingredients in local staples, and add a `know` line with how to ask for it in the local language.
- **Temperatures in °F first**, with °C in parentheses: "86 °F (30 °C)".

## Photos

5 to 8 per brochure, from Wikimedia Commons only, licensed CC0, public domain, CC BY or CC BY-SA. Each must clearly show this place (check the file's title and description) and, where possible, something the brochure recommends: a trail, a market, a street, a dish. One landscape image of at least 1400 px wide is the hero.

Find them with the Commons API, sending a generic User-Agent and nothing personal:

```
curl -s -A "tripster-brochures/1.0 (personal trip planning)" \
  "https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=12&gsrsearch=Tandil%20Lago%20del%20Fuerte&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1600"
```

Use `thumburl` to download, `descriptionurl` as the source, `extmetadata.Artist` (strip HTML) as the credit and `extmetadata.LicenseShortName` as the license. Download each into `img/raw/`, then re-encode it into `img/` with `sips -s format jpeg -s formatOptions 74 --resampleWidth 1600 <raw> --out img/<name>.jpg` (use `--resampleWidth 1000` for non-hero images). Delete `img/raw/` when done. Name files in lowercase ASCII with hyphens.

## content.json

```json
{
  "id": "tandil",
  "title": "Tandil",
  "kicker": "Two nights in the sierras over the New Year long weekend",
  "dates": "Fri 1 – Sun 3 January 2027",
  "nights": 2,
  "lede": "Two to four sentences, second person, tied to the schedule.",
  "plan_status": "One or two sentences: what is decided, what is still open.",
  "hero": "hero",
  "glance": [{"label": "Getting there", "value": "4 h 30 by car, 5 h by bus from Retiro"}],
  "days": [
    {"date": "2027-01-01", "label": "Friday 1 January", "summary": "One sentence on the shape of the day.",
     "items": [
       {"time": "07:30", "title": "Bus from Retiro", "text": "What and why, in two or three sentences.",
        "for": ["steven", "margaret"], "status": "verified", "url": "https://…", "map": "Terminal de Ómnibus de Retiro"}
     ]}
  ],
  "mj": {
    "intro": "Two sentences on what this place offers MJ's four priorities.",
    "food": [PLACE], "shopping": [PLACE], "gifts": [PLACE],
    "runs": [
      {"title": "Lago del Fuerte loop", "distance_km": 3.4, "start": "Where it starts, relative to the lodging area",
       "route": "Turn by turn in plain words", "surface": "Paved path", "best_time": "Before 08:30; shade is thin",
       "safety": "Lighting, traffic, who else is out, anything to avoid", "map": "https://www.google.com/maps/dir/?api=1&…&travelmode=walking",
       "status": "partial"}
    ]
  },
  "steven": {"intro": "Two sentences in the terms of Steven's profile.", "picks": [PLACE]},
  "together": [PLACE],
  "choices": [
    {"question": "Car or bus?", "recommendation": "Car, because …",
     "options": [{"label": "Rental car", "detail": "What it gives and costs"}]}
  ],
  "book": [{"what": "Lodging, cancellable", "by": "Now", "url": "https://…", "note": "Ask about bag storage"}],
  "know": ["Short practical points: weather, cash, closures, safety, what to pack."],
  "images": [
    {"id": "hero", "file": "img/hero.jpg", "alt": "What the photo shows", "caption": "Short caption",
     "credit": "Photographer name", "license": "CC BY-SA 4.0", "source": "https://commons.wikimedia.org/wiki/File:…"}
  ],
  "sources": [{"title": "Name of the page", "url": "https://…", "checked": "2026-11-22"}]
}
```

`PLACE` is:

```json
{"name": "Place name", "area": "Neighborhood or part of town", "text": "What it is and what to get or do, two or three sentences.",
 "for": ["margaret"], "hours": "As found, with closed days", "url": "Its own site or account", "map": "Search text for Google Maps",
 "status": "partial", "image": "optional image id"}
```

Keep `days` to the real days of the segment, and keep runs out of them: `runs` are options a traveler can pick up on any morning, not slots in the plan. Lists: 3 to 6 places in each of `food`, `shopping` and `gifts`; 1 or 2 runs; 3 to 6 Steven picks; up to 4 shared picks. Omit a list rather than pad it, and say in the intro when a place is thin for something.
