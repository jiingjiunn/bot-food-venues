# Data Sources for `food-venues`

- Canonical source: `/home/hermes/second-brain/lunch/merged-food.json`
- This file is the merged output from per-area `*-listing-geo.json` + `*-listing.md` sources.
- It contains flat venue records plus meta coverage of lat/lng ranges by area.
- The lookup must never scan raw markdown or per-area geo JSONs at runtime; treat `merged-food.json` as the authoritative source.
- Regenerate `merged-food.json` from the source listings whenever data changes.
- Any fallback to an old per-area path means the merge pipeline is missing something; fix the merge, not the path.

## Merged-source maintenance

Build `merged-food.json` by:
1. Reading each `*-listing-geo.json` as base venue records for that area.
2. Parsing each paired `*-listing.md`.
3. Flattening:
   - one record per area heading
   - one record per stall under that area
4. Carrying forward: `name`, `address`, `lat`, `lon`, `area`, `type`, `hours`, `meals`, `price`, `cuisine`, `promos`
5. Storing meta of processed files and bounds at the root `meta` key.

Script target shape:
- inputs: list of `*-listing.md`
- outputs: `merged-food.json`
- idempotent; regenerate from source listings before every lookup if the markdown or geo JSONs change.

## Runtime rule

- `food_venues.py` must read ONLY `merged-food.json`.
- Do NOT scan raw markdown or old per-area geo JSONs at runtime.
- If a lookup lacks a field, fix the merge step, not the runtime parser.
