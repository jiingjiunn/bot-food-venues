#!/usr/bin/env python3
"""Regenerate /home/hermes/second-brain/lunch/merged-food.json
from all *-listing-geo.json and *-listing.md files.
"""

import json
import re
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


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    phi1 = __import__("math").radians(lat1)
    phi2 = __import__("math").radians(lat2)
    dphi = __import__("math").radians(lat2 - lat1)
    dlambda = __import__("math").radians(lng2 - lng1)
    a = __import__("math").sin(dphi / 2.0) ** 2 + __import__("math").cos(phi1) * __import__("math").cos(phi2) * __import__("math").sin(dlambda / 2.0) ** 2
    c = 2.0 * __import__("math").atan2(__import__("math").sqrt(a), __import__("math").sqrt(1.0 - a))
    return r * c


def parse_md(md: Path, area: str) -> list[dict]:
    text = md.read_text(encoding="utf-8")
    m = re.search(r'Center:\s*([0-9.\-]+),\s*([0-9.\-]+)', text)
    bounds = {}
    if m:
        bounds['center'] = [float(m.group(1)), float(m.group(2))]
    m = re.search(r'Bounds:\s*lat\s*\[([0-9.\-]+),\s*([0-9.\-]+)\],\s*lng\s*\[([0-9.\-]+),\s*([0-9.\-]+)\]', text)
    if m:
        bounds['bounds'] = {
            'lat': [float(m.group(1)), float(m.group(2))],
            'lng': [float(m.group(3)), float(m.group(4))],
        }

    venues = []
    heading_re = re.compile(r'^(##)\s+(.+)$', re.MULTILINE)
    for h in heading_re.finditer(text):
        heading_text = h.group(2).strip()
        next_h = heading_re.search(text, h.end())
        block = text[h.end(): next_h.start() if next_h else None]

        m_name = re.match(r'^(.*?)(?:\s*\(~[^)]*\))?$', heading_text)
        parent_name = m_name.group(1).strip() if m_name else heading_text
        addr = re.search(r'Address:\s*(.+)', block)
        lat_m = re.search(r'Lat:\s*([0-9.\-]+)', block)
        lng_m = re.search(r'Lng:\s*([0-9.\-]+)', block)
        hours_m = re.search(r'Hours:\s*(.+)', block)
        meals_m = re.search(r'Meals:\s*(.+)', block)
        promos_m = re.search(r'Promos:\s*(.+)', block)
        parent = {
            'name': parent_name,
            'address': addr.group(1).strip() if addr else '',
            'lat': float(lat_m.group(1)) if lat_m else None,
            'lon': float(lng_m.group(1)) if lng_m else None,
            'area': area,
            'type': 'area',
            'source_file': md.name,
            'hours': (hours_m.group(1).strip() if hours_m else ''),
            'meals': (meals_m.group(1).strip() if meals_m else ''),
            'price': '',
            'promos': (promos_m.group(1).strip() if promos_m else ''),
            'cuisine': 'food centre',
            'stalls': [],
        }
        venues.append(parent)

        stall_re = re.compile(r'^###\s+(.+)$', re.MULTILINE)
        seen = set()
        for s in stall_re.finditer(block):
            stall_name = re.sub(r'\(\s*#[^)]*\)', '', s.group(1)).strip()
            stall_block = block[s.end(): stall_re.search(block, s.end()) and stall_re.search(block, s.end()).start() or None]
            def _r(pat): m2 = re.search(pat, stall_block); return m2.group(1).strip() if m2 else ''
            cuisine = _r(r'Cuisine:\s*(.+)')
            price = _r(r'Price:\s*(.+)')
            hours = _r(r'Hours:\s*(.+)')
            meals = _r(r'Meals:\s*(.+)')
            promos = _r(r'Promos:\s*(.+)')
            lat = _r(r'Lat:\s*([0-9.\-]+)')
            lng = _r(r'Lng:\s*([0-9.\-]+)')
            key = stall_name.lower()
            if not key or key in seen:
                continue
            seen.add(key)
            venues.append({
                'name': stall_name,
                'address': parent.get('address') or '',
                'lat': float(lat) if lat else parent.get('lat'),
                'lon': float(lng) if lng else parent.get('lon'),
                'area': area,
                'type': 'stall',
                'source_file': md.name,
                'hours': hours or parent.get('hours') or '',
                'meals': meals or parent.get('meals') or '',
                'price': price,
                'promos': promos or parent.get('promos') or '',
                'cuisine': cuisine,
                'stalls': [],
            })
    return venues, bounds


areas = []
all_venues = []
for md in sorted(ROOT.glob('*-listing.md')):
    area = md.stem.replace('-listing', '').replace('_', '-')
    venues, bounds = parse_md(md, area)
    all_venues.extend(venues)
    areas.append({
        'area': area,
        'md_file': md.name,
        'bounds': bounds,
        'venue_count': len(venues),
    })

if SIDECAR.exists():
    try:
        sidecar = _load_json(SIDECAR, {})
    except Exception:
        sidecar = {}
    sidecar_venues = sidecar.get('venues', [])
    all_venues.extend(sidecar_venues)
    if sidecar_venues:
        areas.append({
            'area': 'manual-additions',
            'md_file': SIDECAR.name,
            'bounds': {},
            'venue_count': len(sidecar_venues),
        })

merged = {
    'meta': {
        'version': '1.0.1',
        'description': 'Merged listings: *-listing-geo + *-listing.md + manual-additions.json',
        'areas': areas,
    },
    'venues': all_venues,
}
out = ROOT / 'merged-food.json'
out.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding='utf-8')
print(f"Wrote {out} ({out.stat().st_size:,} bytes)")
print(f"Areas: {[a['area'] for a in areas]}")
print(f"Total venues: {len(all_venues)}")
