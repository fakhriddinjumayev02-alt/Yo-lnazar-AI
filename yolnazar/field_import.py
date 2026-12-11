"""Yoʻlnazar Dala (Android ilova) eksport ZIP faylini oʻqish va yoʻlga aylantirish.

ZIP tarkibi (format "yolnazar-field", versiya 1):
  <papka>/manifest.json      — koʻrik maʼlumoti (yoʻl, hudud, koʻrikchi, tashkilot, sonlar)
  <papka>/points.geojson     — nuqtalar: nuqson belgilari, jiddiylik, oʻlchovlar, rasm nomi
  <papka>/track.geojson      — yurilgan GPS izi (LineString) va undan topilgan egri joylar
  <papka>/measurements.csv   — oʻlchovlar jadvali
  <papka>/photos/*.jpg       — rasmlar (EXIF ichida GPS bor)

Bu modul Streamlit'ga bogʻliq emas, shuning uchun testlarda toʻgʻridan-toʻgʻri tekshiriladi.
iRAP atributlari faqat TAKLIF sifatida chiqariladi: muhandis "Kodlash" sahifasida tasdiqlaydi.
"""
from __future__ import annotations

import io
import json
import math
import zipfile

from . import geo

FORMAT = "yolnazar-field"
MAX_FILES = 5000
MAX_TOTAL_BYTES = 1_500_000_000      # ochilgandagi umumiy hajm chegarasi (zip-bomba himoyasi)
MAX_JSON_BYTES = 50_000_000
NEAR_M = 40                          # nuqta yoʻl chizigʻidan shu masofadan uzoq boʻlsa, boʻlakka biriktirilmaydi

# Egri radiusi chegaralari — VAQTINCHA (iRAP qoʻllanmasi va Oʻz DSt bilan tekshirilishi kerak).
# GPS izidan faqat R < 400 m ishonchli topiladi, shuning uchun "moderate" taklif qilinmaydi.
CURVE_VERY_SHARP_R = 200
CURVE_SHARP_R = 400


class FieldImportError(ValueError):
    pass


def _find(names, suffix):
    c = [n for n in names if n.endswith(suffix) and "/photos/" not in n and not n.startswith("__MACOSX")]
    return sorted(c, key=len)[0] if c else None


def _norm_measure(m):
    """Eksportdagi nomlarni (parameter, in_range, expected_accuracy) ichki nomlarga keltiradi."""
    m = dict(m)
    m.setdefault("k", m.get("parameter"))
    m.setdefault("inRange", m.get("in_range", True))
    m.setdefault("acc", m.get("expected_accuracy"))
    return m


def read_zip(data: bytes) -> dict:
    """ZIP baytlaridan koʻrikni oʻqiydi. Rasmlar xotiraga baytlar sifatida olinadi (diskka yozilmaydi)."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise FieldImportError("not_zip") from e
    infos = [i for i in zf.infolist() if not i.is_dir()]
    if len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_TOTAL_BYTES:
        raise FieldImportError("too_big")
    names = [i.filename for i in infos]
    man_name = _find(names, "manifest.json")
    if not man_name:
        raise FieldImportError("no_manifest")
    base = man_name[: -len("manifest.json")]

    def read_json(name):
        info = zf.getinfo(name)
        if info.file_size > MAX_JSON_BYTES:
            raise FieldImportError("too_big")
        return json.loads(zf.read(name).decode("utf-8-sig"))

    manifest = read_json(man_name)
    if manifest.get("format") != FORMAT:
        raise FieldImportError("wrong_format")
    if int(manifest.get("format_version", 0)) > 1:
        raise FieldImportError("newer_version")

    points = []
    if base + "points.geojson" in names:
        for f in read_json(base + "points.geojson").get("features", []):
            g = f.get("geometry") or {}
            props = dict(f.get("properties") or {})
            lat = lon = None
            if g.get("type") == "Point" and len(g.get("coordinates", [])) >= 2:
                lon, lat = float(g["coordinates"][0]), float(g["coordinates"][1])
            props["lat"], props["lon"] = lat, lon
            props["tags"] = list(props.get("tags") or [])
            props["measures"] = [_norm_measure(m) for m in (props.get("measures") or []) if isinstance(m, dict)]
            points.append(props)

    track, curves = [], []
    if base + "track.geojson" in names:
        tj = read_json(base + "track.geojson")
        feats = tj.get("features", []) if tj.get("type") == "FeatureCollection" else [tj]
        for f in feats:
            g = f.get("geometry") or {}
            if g.get("type") == "LineString":
                track = [(float(c[1]), float(c[0])) for c in g.get("coordinates", [])]
                curves = list((f.get("properties") or {}).get("curves") or [])
                break

    photos = {}
    for n in names:
        if n.startswith(base + "photos/") and n.lower().endswith((".jpg", ".jpeg")):
            photos[n[len(base):]] = zf.read(n)

    report = zf.read(base + "report.html") if base + "report.html" in names else None
    return {"manifest": manifest, "points": points, "track": track, "curves": curves, "photos": photos,
            "report_html": report}


# --- Geometriya --------------------------------------------------------------

def _xy(origin, p):
    lat0 = math.radians(origin[0])
    return ((p[1] - origin[1]) * math.pi / 180 * geo.R_EARTH * math.cos(lat0),
            (p[0] - origin[0]) * math.pi / 180 * geo.R_EARTH)


def _dist_point_segment(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + u * dx), py - (ay + u * dy))


def nearest_section(sections, lat, lon):
    """(boʻlak indeksi, masofa m). Boʻlak topilmasa (None, inf)."""
    if lat is None or lon is None or not sections:
        return None, math.inf
    origin = (lat, lon)
    best, best_d = None, math.inf
    for i, s in enumerate(sections):
        pts = [_xy(origin, c) for c in s["coords"]]
        for j in range(len(pts) - 1):
            d = _dist_point_segment((0.0, 0.0), pts[j], pts[j + 1])
            if d < best_d:
                best, best_d = i, d
    return best, best_d


def attach_points(sections, points, near_m=NEAR_M):
    """Har nuqtaga 'section_index' va 'dist_to_road_m' qoʻshadi (uzoq nuqtalar uchun None)."""
    for p in points:
        i, d = nearest_section(sections, p.get("lat"), p.get("lon"))
        p["dist_to_road_m"] = None if d == math.inf else round(d, 1)
        p["section_index"] = i if d <= near_m else None
    return points


# --- iRAP atribut takliflari ---------------------------------------------------

def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def code_lane_width(m):
    return "wide" if m > 3.25 else ("medium" if m >= 2.75 else "narrow")


def code_shoulder_paved(m):
    if m < 0.1:
        return "none"
    return "narrow" if m <= 1.0 else ("medium" if m <= 2.4 else "wide")


def code_roadside_distance(m):
    return "0_1" if m < 1 else ("1_5" if m < 5 else ("5_10" if m < 10 else "10p"))


def code_lanes(n):
    n = int(round(n))
    return str(max(1, min(4, n)))


def code_curvature(r):
    if r < CURVE_VERY_SHARP_R:
        return "very_sharp"
    if r < CURVE_SHARP_R:
        return "sharp"
    return None


MEASURE_TO_ATTR = {
    "lanes": ("lanes", code_lanes),
    "lane_width": ("lane_width", code_lane_width),
    "shoulder_paved": ("shoulder_paved", code_shoulder_paved),
    "hazard_dist_left": ("roadside_distance_left", code_roadside_distance),
    "hazard_dist_right": ("roadside_distance_right", code_roadside_distance),
}


def suggest_attributes(section, points, curves):
    """Bitta boʻlak uchun iRAP atribut takliflari.

    Qaytaradi: {attr: {"code", "value", "unit", "basis"}} — basis: oʻlchov usuli yoki manba (izoh uchun).
    """
    out = {}
    vals = {}
    for p in points:
        for m in p.get("measures") or []:
            if m.get("k") in MEASURE_TO_ATTR and isinstance(m.get("value"), (int, float)) and m.get("inRange", True) is not False:
                vals.setdefault(m["k"], []).append(m)
    for k, ms in vals.items():
        attr, fn = MEASURE_TO_ATTR[k]
        v = _median([m["value"] for m in ms])
        out[attr] = {"code": fn(v), "value": round(v, 2), "unit": ms[0].get("unit", "m"),
                     "basis": ",".join(sorted({m.get("method", "?") for m in ms})), "n": len(ms)}
    # Egri: boʻlak oraligʻiga tushgan eng kichik radius
    rs = [c["min_radius_m"] for c in curves or []
          if c.get("min_radius_m") and c.get("from_m", 0) <= section["end_m"] and c.get("to_m", 0) >= section["start_m"]]
    if rs:
        code = code_curvature(min(rs))
        if code:
            out["curvature"] = {"code": code, "value": round(min(rs)), "unit": "m", "basis": "gps_track", "n": len(rs)}
    # Qoplama holati: chuqur yoki yoriq jiddiyligi 3 boʻlsa "poor", 2 boʻlsa "medium"
    sev = [int(p.get("severity") or 0) for p in points
           if set(p.get("tags") or []) & {"pothole", "crack", "rut", "edge", "patch"}]
    if sev:
        mx = max(sev)
        if mx >= 2:
            out["road_condition"] = {"code": "poor" if mx >= 3 else "medium", "value": mx, "unit": "", "basis": "defect_tags",
                                     "n": len(sev)}
    return out


def build_road(survey: dict):
    """Izdan 100 m boʻlaklar, nuqtalarni biriktirish va har boʻlak uchun takliflar.

    Qaytaradi: (sections, points). Har boʻlakda 'suggested' (taklif) va 'n_points' bor.
    """
    track = survey["track"]
    if len(track) < 2 or geo.line_length(track) < 20:
        raise FieldImportError("no_track")
    sections = geo.split_line(track)
    points = attach_points(sections, [dict(p) for p in survey["points"]])
    for i, s in enumerate(sections):
        sp = [p for p in points if p.get("section_index") == i]
        s["n_points"] = len(sp)
        s["n_defects"] = sum(1 for p in sp if p.get("tags"))
        s["suggested"] = suggest_attributes(s, sp, survey.get("curves"))
    return sections, points


def section_note(sugg: dict, lang_t) -> str:
    """Boʻlak izohi: qaysi atribut nimadan taklif qilingani (muhandis koʻrishi uchun)."""
    parts = []
    for attr, s in sugg.items():
        v = f"{s['value']} {s['unit']}".strip()
        parts.append(f"{attr}={s['code']} ({v}; {s['basis']})")
    return lang_t("fi_note_prefix") + " " + "; ".join(parts) if parts else ""
