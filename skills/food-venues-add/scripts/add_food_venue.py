#!/usr/bin/env python3
"""Append one food venue record to manual-additions.json."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path("/home/hermes/second-brain/lunch")
SIDECAR = ROOT / "manual-additions.json"


def _load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def _write_json(path: Path, data):
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Add food venue to manual sidecar")
    parser.add_argument("--name", required=True)
    parser.add_argument("--address", default="")
    parser.add_argument("--lat", type=float, default=None)
    parser.add_argument("--lon", type=float, default=None)
    parser.add_argument("--area", default="unknown")
    parser.add_argument("--cuisine", default="")
    parser.add_argument("--meals", default="")
    parser.add_argument("--price", default="")
    parser.add_argument("--hours", default="")
    parser.add_argument("--promos", default="")
    parser.add_argument("--query", default="manual_add")
    args = parser.parse_args()

    used_fields = {k for k, v in vars(args).items() if k not in {"name", "query"} and v}

    record = {
        "name": args.name.strip(),
        "address": args.address.strip(),
        "lat": args.lat,
        "lon": args.lon,
        "area": args.area.strip() or "unknown",
        "type": "stall",
        "source_file": f"manual_add:{args.query}",
        "cuisine": args.cuisine.strip(),
        "meals": args.meals.strip(),
        "price": args.price.strip(),
        "hours": args.hours.strip(),
        "promos": args.promos.strip(),
        "stalls": [],
    }

    used_fields.update({"name", "src/query"})

    data = _load_json(SIDECAR, {"meta": {"version": "1.0.0"}, "venues": []})
    venues = data.get("venues", [])

    lower_name = args.name.strip().lower()
    lower_area = (args.area or "unknown").strip().lower()
    for existing in venues:
        if (
            existing.get("name", "").strip().lower() == lower_name
            and existing.get("area", "unknown").strip().lower() == lower_area
        ):
            print(f"Duplicate skipped: {args.name} [{lower_area}]")
            sys.exit(0)

    venues.append(record)
    data["venues"] = venues
    _write_json(SIDECAR, data)

    fields_display = ", ".join(sorted(used_fields))
    print(f"Added: {args.name} [{lower_area}]")
    print(f"Fields set: {fields_display}")


if __name__ == "__main__":
    main()
