# Lane library

Reusable research lanes. The scout picks from these when a traveler's profile calls for one, adapts the brief to the destination, and writes new lanes for anything not covered here. A lane is used because someone in the party cares about it, never because it is on this list.

Each card gives what the lane covers, which profile sections calibrate it, and the rules that carry over into the lane's `verify_rules`.

## coffee
Independent specialty coffee. Profile: `coffee`, `context_signals`.
- Favor shops with a point of view: own roasting, multi-roaster programs, a pastry program, a room worth sitting in.
- Note seating, outdoor tables, laptop policy and opening time; early openers matter for mornings.
- Verify: independent (not a chain), hours, and any roasting or pastry claim.

## food
Neighborhood restaurants and casual eating. Profile: `food`, `context_signals`.
- Rank by the profile's cuisines and dining style, then add the local cooking the destination does best in a form that fits the profile.
- Record price level, whether booking is needed, outdoor seating, and the local meal times.
- Verify: operating, hours and closed days, booking requirement, and any dietary claim.

## vintage
Curated vintage, thrift and consignment. Profile: `shopping.vintage_preferences`, `shopping`.
- Curation over volume. Note eras, categories, price level and how often stock turns.
- Verify: carries the categories the profile cares about (for example menswear), and its opening days, which are often short.

## menswear
New clothing shops matching the profile's aesthetic. Profile: `shopping.new_clothing_preferences`, `shopping`.
- Include local makers and workshops with the same values, not only stockists of brands the traveler already knows.
- Verify: actually sells men's clothing; every brand or maker named is confirmed on the shop's own site or a stockist page. Never infer a brand list from a shop's name or look.

## books
Used, rare and independent bookshops, plus print magazines. Profile: `books`.
- Note language coverage: say whether there is anything to read in the traveler's languages, and what else rewards browsing (art, design, maps, photography).
- Verify: operating and hours; used and rare shops keep irregular ones.

## records
Used record shops and listening bars. Profile: `music`, `travel.interests`.
- A record shop also signals the right kind of neighborhood; report clusters to the coordinator.
- Verify: operating, hours, and any in-store event dates.

## lifestyle-craft
Concept stores and single-craft shops: ceramics, stationery, tea, chocolate, apothecary, homeware. Profile: `shopping.lifestyle_shops`, `shopping.things_prefer_to_buy`.
- Favor places where the thing is made or chosen by the person behind the counter.
- Verify: physical shop with regular hours, not online-only or appointment-only unless stated.

## makers-leather
Leatherworkers, workshops and local craft traditions. Profile: `shopping`, `context_signals`.
- Adapt to the destination's own craft: find what is made here and by whom.
- Record whether the workshop is visible, whether repairs or custom work are offered, and lead times that matter for a short visit versus a long stay.
- Verify: made locally by the maker, not resold; opening arrangements.

## markets-events
Outdoor markets, fairs, street festivals and anything dated. Profile: `travel.interests`.
- Every entry needs its days and times, and for events the exact dates. Include only what runs during the segment dates, and note near misses.
- Verify: runs on the stated days during the trip dates, including seasonal pauses; current location.

## parks-nature
Parks, botanical gardens, squares, waterfronts, reserves and native wildlife. Profile: `travel.interests`, `travel.avoid`, `outdoors`.
- Note shade, seating, the best time of day in this season, and what wildlife is realistically seen.
- Verify: opening hours and closed days, entry rules, and any seasonal closure.

## art-design
Galleries, design museums, architecture and street art. Profile: `travel.interests`, `travel.avoid`.
- Apply the profile's avoids strictly; they often rule out a destination's headline sights.
- Verify: current exhibitions for the dates, closed days, booking.

## transport-curiosities
Unusual ways to move: historic lines, ferries, funiculars, cable cars, boats. Profile: `travel.interests`.
- Prefer ones that are also useful for getting somewhere on the plan.
- Verify: currently running, timetable for the dates, how to pay.

## trails
Walks and hikes. Profile: `outdoors`.
- Give distance, time, difficulty, whether it is a loop, how busy it gets and when to start to avoid crowds.
- Verify: current access and conditions, parking or transport to the trailhead, season-specific hazards.

## work-spots
Places to work for a few hours. Used when the brief says the party is working. Profile: `coffee`, `stay`.
- Record wifi, power, noise, laptop policy and how long staying is comfortable.
- Verify: laptop policy and hours from the place itself or recent reports.

## excursions
Day trips and one-to-three-night trips from a stay's base. Profile: all.
- Each entry is a destination, not a venue: why it fits, nights needed, door-to-door time and modes, booking lead time, and the best day pattern.
- Verify: transport timetables and operating days for the dates, entry requirements, and anything that sells out.
