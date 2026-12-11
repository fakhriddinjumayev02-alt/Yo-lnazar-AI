"""Geometriya: yoʻl chizigʻini olish (OpenStreetMap, GeoJSON, GPX) va 100 m boʻlaklarga boʻlish.

Koordinatalar hamma joyda (lat, lon) tartibida saqlanadi.
"""
from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET

import requests

from .settings import OVERPASS_URL, SECTION_LENGTH_M

R_EARTH = 6371008.8


def haversine(p1, p2):
    lat1, lon1 = map(math.radians, p1)
    lat2, lon2 = map(math.radians, p2)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * R_EARTH * math.asin(math.sqrt(a))


def line_length(coords):
    return sum(haversine(coords[i], coords[i + 1]) for i in range(len(coords) - 1))


def _interp(p1, p2, t):
    return (p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t)


def split_line(coords, step=SECTION_LENGTH_M):
    """Chiziqni `step` metrli boʻlaklarga boʻladi. Oxirgi boʻlak qisqaroq boʻlishi mumkin.

    Qaytaradi: [{"start_m", "end_m", "coords": [(lat, lon), ...]}]
    """
    coords = [tuple(map(float, c)) for c in coords]
    if len(coords) < 2:
        return []
    sections, cur, cur_start, acc = [], [coords[0]], 0.0, 0.0
    target = step
    for i in range(len(coords) - 1):
        a, b = coords[i], coords[i + 1]
        seg = haversine(a, b)
        pos = 0.0
        while seg > 0 and acc + (seg - pos) >= target - 1e-9:
            need = target - acc
            pos += need
            p = _interp(a, b, pos / seg)
            cur.append(p)
            sections.append({"start_m": cur_start, "end_m": target, "coords": cur})
            cur, cur_start, acc = [p], target, target
            target += step
        acc += seg - pos
        if seg > 0:
            cur.append(b)
    if len(cur) > 1 and acc - cur_start > 1.0:
        sections.append({"start_m": cur_start, "end_m": acc, "coords": cur})
    return sections


# --- Fayldan oʻqish -----------------------------------------------------------

def parse_geojson(text):
    """GeoJSON (LineString yoki MultiLineString) dan bitta chiziq qaytaradi."""
    data = json.loads(text)
    feats = data.get("features") if data.get("type") == "FeatureCollection" else [data]
    lines = []
    for f in feats:
        geom = f.get("geometry", f)
        if geom["type"] == "LineString":
            lines.append([(c[1], c[0]) for c in geom["coordinates"]])
        elif geom["type"] == "MultiLineString":
            for part in geom["coordinates"]:
                lines.append([(c[1], c[0]) for c in part])
    if not lines:
        raise ValueError("Faylda LineString topilmadi")
    return chain_lines(lines)


def parse_gpx(text):
    """GPX trek yoki marshrutdan nuqtalar ketma-ketligini qaytaradi."""
    root = ET.fromstring(text)
    pts = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("trkpt", "rtept"):
            pts.append((float(el.attrib["lat"]), float(el.attrib["lon"])))
    if len(pts) < 2:
        raise ValueError("GPX faylda nuqtalar topilmadi")
    return pts


# --- OpenStreetMap ------------------------------------------------------------

def build_overpass_query(street, city):
    s = street.replace('"', "")
    c = city.replace('"', "")
    return f"""
[out:json][timeout:60];
area["boundary"="administrative"][~"^name(:uz|:ru|:en)?$"~"^{c}$",i]->.a;
way(area.a)["highway"][~"^name(:uz|:ru|:en)?$"~"{s}",i];
out geom tags;
"""


def fetch_osm_ways(street, city, timeout=90):
    """Overpass API orqali koʻcha boʻlaklarini oladi (internet kerak)."""
    q = build_overpass_query(street, city)
    r = requests.post(OVERPASS_URL, data={"data": q}, timeout=timeout,
                      headers={"User-Agent": "Yolnazar-AI/0.1"})
    r.raise_for_status()
    return parse_overpass(r.json())


def parse_overpass(data):
    ways = []
    for el in data.get("elements", []):
        if el.get("type") != "way" or "geometry" not in el:
            continue
        coords = [(g["lat"], g["lon"]) for g in el["geometry"]]
        tags = el.get("tags", {})
        ways.append({"id": el["id"], "name": tags.get("name", ""), "highway": tags.get("highway", ""),
                     "lanes": tags.get("lanes"), "maxspeed": tags.get("maxspeed"),
                     "oneway": tags.get("oneway"), "coords": coords, "length_m": line_length(coords)})
    return ways


def chain_lines(lines, tol_m=25.0):
    """Bir nechta chiziqni uchlari tutashgan joyidan bitta uzun chiziqqa ulaydi.

    Eng uzun chiziqdan boshlanadi va ikki uchiga yaqin (tol_m) chiziqlar qoʻshib boriladi.
    Ulanmagan qismlar tashlab yuboriladi (masalan, ikkinchi qatnov qismi yoki tarmoqlar).
    """
    rest = [list(l) for l in lines if len(l) >= 2]
    if not rest:
        return []
    rest.sort(key=line_length, reverse=True)
    chain = rest.pop(0)
    changed = True
    while changed and rest:
        changed = False
        best = None
        for i, l in enumerate(rest):
            for end in ("head", "tail"):
                p = chain[0] if end == "head" else chain[-1]
                for rev in (False, True):
                    q = l[-1] if (end == "head") != rev else l[0]
                    # head: l oxiri chain boshiga ulansin; tail: l boshi chain oxiriga
                    d = haversine(p, q)
                    if d <= tol_m and (best is None or d < best[0]):
                        best = (d, i, end, rev)
        if best:
            _, i, end, rev = best
            l = rest.pop(i)
            if rev:
                l = l[::-1]
            if end == "head":
                chain = l[:-1] + chain if haversine(l[-1], chain[0]) < 0.5 else l + chain
            else:
                chain = chain + (l[1:] if haversine(chain[-1], l[0]) < 0.5 else l)
            changed = True
    return chain


def osm_hints(ways):
    """OSM teglaridan boʻlak atributlari uchun dastlabki taxminlar (muhandis tekshiradi)."""
    hints = {}
    lanes = [w["lanes"] for w in ways if w.get("lanes")]
    oneway = any(w.get("oneway") == "yes" for w in ways)
    if lanes:
        try:
            n = int(str(lanes[0]).split(";")[0])
            per_dir = n if oneway else max(1, n // 2)
            hints["lanes"] = str(min(per_dir, 4))
        except ValueError:
            pass
    speeds = [w["maxspeed"] for w in ways if w.get("maxspeed")]
    if speeds:
        try:
            v = int(str(speeds[0]).split()[0])
            hints["speed_limit"] = v
            hints["operating_speed"] = v
        except ValueError:
            pass
    if oneway:
        hints["median_type"] = "one_way"
    return hints
