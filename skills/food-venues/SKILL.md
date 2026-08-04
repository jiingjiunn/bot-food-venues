---
name: food-venues
description: "Suggest nearby food-venues and browse saved listings."
version: 0.5.0
author: Hermes Agent
triggers:
  - food-venues
  - food venues
  - lunch
  - food near me
---

# Location-Based Food Venue Suggestions

Find food venues from a dropped pin, text address, or a `--random` command.
Search nearby first within 5 km. Default output for a pin drop is one randomised individual venue, not a mall aggregate.

## Trigger behaviour

- If the user drops a location pin: use the coordinates as the search origin, then immediately run the local script with `--random --max-distance 1.0 --query ""`.
- The default output for a pin drop is therefore one randomised venue suggestion, not a full list.
- When responding to a pin drop, also echo the map link the user shared so they can keep or open it easily.
- If the user sends `--random` text without a pin: treat it like a dropped pin and run the script with `--random --max-distance 1.0 --query ""`.
- If the user gives a textual location (e.g. "Tampines" or "Expo MRT"): geocode it to coordinates first (the lookup script only accepts `lat,lng`), then run `--random --max-distance 1.0 --query ""` unless they ask for a list or add a keyword.
- If the user adds a keyword (e.g. "sushi"), include `--query "sushi"` in the invocation so the random pick is still filtered by that keyword.
- When nothing suitable is returned for the origin, expand the search radius (up to ~5 km by default) before falling back to a simple web search for food near that area.
- **Do not second-guess the pin.** Even if the coordinates seem off to the model, use the pin as the origin.

## Preferred lookup order

1. If source listings changed, run `scripts/merge_food.py` first to regenerate `merged-food.json`.
2. Run the canonical lookup script against `/home/hermes/second-brain/lunch/merged-food.json` only.
3. Present results in a short bullet list with: name, distance if available, and a one-line note.
4. When the user sends `--random`, pick exactly one result at random from the first usable result set.
5. Never scan raw markdown or per-area geo JSONs at runtime.

## Output format for single suggestions

Use this exact template for `--random` or any pin-drop result:

```
Random pick from your current pin (lat,lng):

- {Venue name} (~{distance} km walking)
- Hours: ...
- Meals: ...
- Price: ...
- Promos: ...

Map: https://www.google.com/maps/search/?api=1&query={Venue name}
```

Always include the map link. Only include the metadata lines that are actually available in the data.

## Data sources

Primary:
- `/home/hermes/second-brain/lunch/merged-food.json`
  - Merged, flat, deduplicated list generated from `*-listing-geo.json` + `*-listing.md`
  - **Do not scan raw markdown or per-area geo JSONs at runtime**

Source listings (for regeneration only):
- `/home/hermes/second-brain/lunch/*-listing.md`
- `/home/hermes/second-brain/lunch/*-listing-geo.json`

Fallback:
- Web search when local sources return no suitable match.

## Pitfalls

- Mall-only/location aggregates such as `Tampines Mall — Food venues within mall` must be filtered out; return individual stores/stalls instead.
- Do not override or "correct" the user's pin coordinates. Use the pin as the origin, even if it seems off to the model.
- If the local script returns nothing suitable, say so explicitly and expand the search radius before falling back to web.
- If underlying listings change, run `scripts/merge_food.py` first to rebuild `merged-food.json`, then search.
- The lookup script accepts only `lat,lng`. If the user gives a textual location, geocode it first.

## Script invocation

```bash
python3 /home/hermes/.hermes/profiles/food-venues/skills/food-venues/scripts/merge_food.py
```

```bash
python3 /home/hermes/.hermes/profiles/food-venues/skills/food-venues/scripts/food_venues.py \
  --origin "LAT,LNG" \
  --max-distance 5.0 \
  --query ""
```

Add `--random` to return one randomised venue.

## Promo filtering

- `--has-promo` must check the `promos` field from `merged-food.json`, not just the `name` and `address` fields.
- Only sites with actual promo text should be returned.

## Parser assumptions

- The lookup uses `merged-food.json` directly.
- Distance is computed by haversine.
- If `--origin` is missing, all venues are returned.
- Do not suggest mall-only/location aggregates; suggest individual stores/stalls instead.
- When running into issues finding the right file, use direct Python inspection of `/home/hermes/second-brain/lunch/merged-food.json` to verify content and schema before changing parser logic.
