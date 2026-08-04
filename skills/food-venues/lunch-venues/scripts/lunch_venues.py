#!/usr/bin/env python3
"""Lunch venue lookup for Tampines Central."""

import argparse
import re
import sys
from pathlib import Path

LISTING = Path("/home/yvettenee/second-brain/lunch/tampines-listing.md")

_META_LINE_PREFIXES = [
    "address:",
    "hours:",
    "promos:",
    "lat:",
    "lng:",
    "meals:",
    "cuisine:",
    "price:",
    "morning:",
    "a.m.",
    "p.m.",
    "m.",
]


def _is_metadata_item(line: str) -> bool:
    s = line.strip()
    if not s.startswith("- "):
        return False
    body = s[2:].strip().lower()
    if not body:
        return True
    for prefix in _META_LINE_PREFIXES:
        if body.startswith(prefix):
            return True
    return False


def _format_price_max(item: str, default: float = 999.0) -> float:
    text = item
    m = re.search(r"from\s+([0-9]+(?:\.[0-9]+)?)\s*sgd", text, re.IGNORECASE)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            pass
    nums = [float(n) for n in re.findall(r"[0-9]+(?:\.[0-9]+)?", text)]
    if len(nums) >= 2:
        return max(nums[:2])
    if len(nums) == 1:
        return nums[0]
    return default


def parse_listing() -> list[dict]:
    sections: list[dict] = []
    current: dict | None = None

    with LISTING.open("r", encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")

            # Area header
            m = re.match(r"^## (.+) \(([^)]+)\)$", line.strip())
            if m:
                current = {
                    "name": m.group(1).strip(),
                    "meta": m.group(2).strip(),
                    "address": "",
                    "hours": "",
                    "promos": "",
                    "items": [],
                }
                sections.append(current)
                continue

            if current is None:
                continue

            stripped = line.strip()

            if stripped.startswith("- Address:"):
                current["address"] = stripped[len("- Address:") :].strip()
                continue

            if stripped.startswith("- Hours:"):
                current["hours"] = stripped[len("- Hours:") :].strip()
                continue

            if stripped.startswith("- Promos:"):
                current["promos"] = stripped[len("- Promos:") :].strip()
                continue

            if stripped.startswith("- Stalls:"):
                continue

            if _is_metadata_item(line):
                continue

            if stripped.startswith("- ") or stripped.startswith("  - "):
                item = stripped.lstrip("- ").strip()
                if item:
                    current["items"].append(item)
                continue

    return sections


def _distance_from_meta(meta: str) -> float | None:
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*km", meta)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def _matches_query(record: dict, query: str) -> bool:
    if not query:
        return True
    haystack = " | ".join(
        [record["name"]] + record["items"] + [record.get("address", ""), record.get("hours", "")]
    ).lower()
    return query.lower() in haystack


def _matches_price(record: dict, ceiling: float) -> bool:
    items = record.get("items", [])
    if not items:
        return False
    prices = [_format_price_max(item) for item in items]
    if not prices:
        return True
    return min(prices) <= ceiling


def _has_promo(record: dict) -> bool:
    promos = (record.get("promos") or "").lower()
    if promos and "none listed" not in promos:
        return True
    keywords = ("promo", "discount", "deal", "voucher", "special")
    joined = " ".join(record.get("items", [])).lower()
    return any(k in joined for k in keywords)


def main() -> None:
    parser = argparse.ArgumentParser(description="Lunch venue lookup")
    parser.add_argument("--max-distance", type=float, default=None, help="Max walking distance in km")
    parser.add_argument("--max-price", type=float, default=None, help="Max item price in SGD")
    parser.add_argument("--query", default="", help="Keyword filter for venue or item")
    parser.add_argument("--random", action="store_true", help="Pick one matching venue at random")
    parser.add_argument(
        "--has-promo",
        action="store_true",
        help="Only return outlets that have promos listed",
    )
    args = parser.parse_args()

    if not LISTING.exists():
        print(f"Listing not found: {LISTING}", file=sys.stderr)
        sys.exit(1)

    sections = parse_listing()
    matching: list[dict] = []

    for sec in sections:
        dist = _distance_from_meta(sec.get("meta", ""))
        if args.max_distance is not None and (dist is None or dist > args.max_distance):
            continue
        if args.max_price is not None and not _matches_price(sec, args.max_price):
            continue
        if not _matches_query(sec, args.query):
            continue
        if args.has_promo and not _has_promo(sec):
            continue
        matching.append(sec)

    if not matching:
        print("No matching lunch venues found.")
        return

    if args.random:
        selections = []
        for sec in matching:
            if sec["items"]:
                selections.extend(sec["items"])
        if not selections:
            print("No matching lunch venues found.")
            return
        item = selections[random.randrange(len(selections))]
        sec = next(sec for sec in matching if item in sec["items"])
        print("Reference: OCBC Tampines Centre 2, 31 Tampines Avenue 4")
        print()
        print(f"- {sec['name']} ({sec['meta']})")
        if sec["address"]:
            print(f"  {sec['address']}")
        if sec["hours"]:
            print(f"  Hours: {sec['hours']}")
        if sec.get("promos"):
            print(f"  Promos: {sec['promos']}")
        print(f"  Suggestion: {item}")
        return

    print("Reference: OCBC Tampines Centre 2, 31 Tampines Avenue 4")
    print()
    for sec in matching:
        print(f"- {sec['name']} ({sec['meta']})")
        if sec["address"]:
            print(f"  {sec['address']}")
        if sec["hours"]:
            print(f"  Hours: {sec['hours']}")
        if sec.get("promos"):
            print(f"  Promos: {sec['promos']}")
        if sec["items"]:
            print("  Items:")
            for it in sec["items"]:
                print(f"  - {it}")
        print()


if __name__ == "__main__":
    main()
