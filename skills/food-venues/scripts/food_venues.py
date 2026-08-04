#!/usr/bin/env python3
"""Location-based food venue lookup.

Single merged source: `/home/hermes/second-brain/lunch/merged-food.json`.
"""

import argparse
import json
import math
import random
import re
import sys
from pathlib import Path


MERGED_FOOD = Path("/home/hermes/second-brain/lunch/merged-food.json")


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return r * c


def _load_merged_venues() -> tuple[list[dict], dict]:
    if not MERGED_FOOD.exists():
        return [], {}
    with MERGED_FOOD.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    meta = data.get("meta", {}) if isinstance(data, dict) else {}
    venues: list[dict] = []
    seen: set[str] = set()
    for item in data.get("venues", []):
        if not isinstance(item, dict):
            continue
        key = (item.get("area") or item.get("source_file") or "")
        name = (item.get("name") or "").strip()
        dedupe = f"{key}|{name}"
        if not name or dedupe in seen:
            continue
        seen.add(dedupe)
        venues.append(item)
    return venues, meta


def _is_mall_aggregate(name: str) -> bool:
    lowered = name.lower()
    if not re.search(r"\b(?:mall|centre|center)\b", lowered):
        return False
    return any(
        token in lowered
        for token in [
            "food venues within mall",
            "— food venues",
            "shopping mall",
            "shopping centre",
        ]
    )


def _null_coords(v: dict) -> tuple[float | None, float | None]:
    lat = v.get("lat")
    lng = v.get("lon")
    if lat in (None, "") or lng in (None, ""):
        return None, None
    try:
        return float(lat), float(lng)
    except Exception:
        return None, None


def _vec_dist(venue: dict, origin: tuple[float, float] | None) -> float | None:
    if origin is None:
        return None
    lat, lng = _null_coords(venue)
    if lat is None or lng is None:
        return None
    return _haversine_km(origin[0], origin[1], lat, lng)


def _matches_query(record: dict, query: str) -> bool:
    if not query:
        return True
    haystack = " | ".join([
        record.get("name", ""),
        record.get("address", ""),
    ]).lower()
    return query.lower() in haystack


def main() -> None:
    parser = argparse.ArgumentParser(description="Location-based food venue lookup")
    parser.add_argument("--origin", default="", help="Origin as latitude,longitude")
    parser.add_argument("--max-distance", type=float, default=1.0, help="Max distance in km")
    parser.add_argument("--query", default="", help="Keyword filter for venue name or address")
    parser.add_argument("--random", action="store_true", help="Pick one matching venue at random")
    parser.add_argument("--has-promo", action="store_true", help="Only return venues whose promo text suggests promos")
    parser.add_argument("--search-all", action="store_true", help="Ignored; keep compatibility")
    args = parser.parse_args()

    venues, meta = _load_merged_venues()

    origin: tuple[float, float] | None = None
    if args.origin:
        try:
            lat_str, lng_str = args.origin.split(",", 1)
            origin = (float(lat_str.strip()), float(lng_str.strip()))
        except Exception:
            origin = None

    filtered = [v for v in venues if not _is_mall_aggregate(v.get("name", "")) and _matches_query(v, args.query)]
    distances = {id(v): _vec_dist(v, origin) for v in filtered}

    base: list[dict] = []
    for v in filtered:
        dist = distances.get(id(v))
        if args.max_distance is not None and isinstance(dist, (int, float)) and dist > args.max_distance:
            continue
        base.append({
            "name": (v.get("name") or "").strip(),
            "address": (v.get("address") or "").strip(),
            "origin_distance": dist,
            "hours": (v.get("hours") or "").strip(),
            "meals": (v.get("meals") or "").strip(),
            "price": (v.get("price") or "").strip(),
            "promos": (v.get("promos") or "").strip() if not isinstance(v.get("promos"), list) else ", ".join(v.get("promos") or []),
        })

    combined = [v for v in base if v.get("name")]

    if args.has_promo:
        def _has_promo(record: dict) -> bool:
            field = (record.get("promos") or "").lower()
            name = (record.get("name") or "").lower()
            addr = (record.get("address") or "").lower()
            keywords = ["promo", "discount", "deal", "voucher", "special", "off", "%"]
            text = field + " " + name + " " + addr
            return any(keyword in text for keyword in keywords)
        combined = [v for v in combined if _has_promo(v)]

    if not combined:
        print("No matching venues found.")
        return

    def _sort_key(v: dict):
        d = v.get("origin_distance")
        return 0 if d is None else d

    combined = sorted(combined, key=_sort_key)

    def _fmt(dist: float | None) -> str:
        return f"~{dist:.2f} km walking" if isinstance(dist, (int, float)) else "unknown distance"

    if args.random:
        choice = combined[random.randrange(len(combined))]
        dist = choice.get("origin_distance")
        origin_display = args.origin or ""
        print(f"Random pick from your current pin ({origin_display}):")
        print()
        print(f"- {choice.get('name')} ({_fmt(dist)})")
        for label, value in [
            ("Hours", choice.get("hours")),
            ("Meals", choice.get("meals")),
            ("Price", choice.get("price")),
            ("Promos", choice.get("promos")),
        ]:
            if value:
                print(f"- {label}: {value}")
        print()
        print(f"Map: https://www.google.com/maps/search/?api=1&query={choice.get('name','').replace(' ', '+')}")
        return

    print(f"Reference: merged-food.json")
    print()
    seen_names: set[str] = set()
    for venue in combined:
        name = venue.get("name")
        dist = venue.get("origin_distance")
        if not name or name.lower() in seen_names:
            continue
        seen_names.add(name.lower())
        print(f"- {name} ({_fmt(dist)})")
        for label, value in [
            ("Hours", venue.get("hours")),
            ("Meals", venue.get("meals")),
            ("Price", venue.get("price")),
            ("Promos", venue.get("promos")),
        ]:
            if value:
                print(f"- {label}: {value}")
        print()


if __name__ == "__main__":
    main()
