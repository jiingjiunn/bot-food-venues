---
name: food-venues-add
description: "Discover new food venues around an origin and append them to the curated listing."
version: 0.1.0
author: Hermes Agent
triggers:
  - add food
  - add venue
  - discover food
  - new places
---

# Add Food Locations

Find new food venues around a given address or coordinate, then append them to the curated dataset (`merged-food.json`) via a sidecar file so they survive regenerations.

## Data flow
1. Merge source markdown files into `merged-food.json` as usual.
2. A sidecar `manual-additions.json` lives beside `merged-food.json`.
3. `merge_food.py` merges sidecar entries into the final output.
4. `food_venues.py` reads only `merged-food.json`, which already includes manual entries.

## Invariants
- **Append-only for sidecar.** Never rewrite `merged-food.json` directly; always add records to `manual-additions.json` and re-run `merge_food.py`.
- **Deduplicate by `name` + `area`.** Skip records already present in `merged-food.json` or in the sidecar itself.
- **Fail closed on unknown geo.** If geocoding fails, still add the venue but omit `lat`/`lon`; assign `area` as best known nearby region or `unknown`.
- **Provenance.** Set `source_file` to `manual_add:<search_query>` or `manual_add` so entries can be traced.

## Workflow when user asks to discover nearby food

1. **Origin:** Accept an address string or `lat,lng`.
   - If string, geocode with Nominatim: `https://nominatim.openstreetmap.org/search?q=<query>&format=json&limit=1`
   - If geocoding fails, ask the user to drop a pin or share coordinates.

2. **Web search:**
   - Query `"<keyword> food near <origin> Singapore"` (omit keyword if none given).
   - Use `web_search` and `web_extract` on top results to extract venue names and addresses.
   - Accept candidate names from titles, listicles, review pages.

3. **Dedup check:**
   - Load `merged-food.json` and `manual-additions.json`.
   - Build a set of `(name.lower(), area.lower())`.
   - Skip exact and near-duplicate matches.

4. **Add candidates:**
   - For each new candidate, call:
     ```bash
     python3 /home/hermes/.hermes/profiles/food-venues/skills/food-venues-add/scripts/add_food_venue.py \
       --name "Venue" \
       --address "Address" \
       --lat 1.33528 --lon 103.96194 \
       --area "expo" \
       --cuisine "..." \
       --meals "..." \
       --price "..." \
       --hours "..." \
       --query "food near Expo MRT Singapore"
     ```
   - If attribute unknown, omit it so the record uses the field's default.

5. **Rebuild:**
   - Always run `merge_food.py` after any addition so `merged-food.json` is updated:
     ```bash
     python3 /home/hermes/.hermes/profiles/food-venues/skills/food-venues/scripts/merge_food.py
     ```

6. **Confirm to user:** Report how many venues were added and the area searched.

## Output expectations
- Compact, bullet-style confirmation with venue name, area, and any metadata found.
- Flag when no new venues were found in the search, and offer to broaden the query or location.
