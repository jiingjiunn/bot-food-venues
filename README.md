# Food Venues Bot Profile

This repository contains the food venue listings and custom skills for the Hermes Agent `food-venues` profile.

## Contents

### Food Listings (`/`)
- `merged-food.json` - Main consolidated food venue database
- `manual-additions.json` - Manually added venues
- `venues-geo.json` - Geo-encoded venue data
- `*-listing.md` - Markdown listings by area
- `*-listing-geo.json` - Geo-encoded listings by area

### Custom Skills (`/skills/`)
- `food-venues/` - Core food venue lookup skills
  - `scripts/food_venues.py` - Main venue search logic
  - `scripts/merge_food.py` - Data merging script
  - `references/data-sources.md` - Data source documentation
  - `lunch-venues/` - Lunch-specific venue skills
  - `food-venues-add/` - Venue addition skills
- Other utility skills for research, messaging, creative work, etc.

## Usage

1. Clone this repo
2. Copy food listings to `~/second-brain/lunch/`
3. Copy skills to `~/.hermes/profiles/food-venues/skills/`
4. Configure Hermes profile with `TELEGRAM_BOT_TOKEN` and other secrets in `.env`

## Sync Script

Run `./sync.sh` to sync changes back to the Hermes profile directories.