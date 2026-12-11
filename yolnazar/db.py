"""Maʼlumotlar bazasi (SQLite). Serverga koʻchirishda shu modulni PostgreSQL'ga moslash kifoya."""
from __future__ import annotations

import json
import re
import shutil
import sqlite3
from datetime import datetime

from .i18n import t
from .settings import DB_PATH

# Manba maydonidagi ichki qiymatlar (bazada shunday saqlanadi, ekranda tarjima qilinadi)
SOURCE_KEYS = {"namuna": "src_sample", "OpenStreetMap": "src_osm", "fayl": "src_file", "dala": "src_field"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS roads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    city TEXT,
    source TEXT,
    is_sample INTEGER DEFAULT 0,
    notes TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS sections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    road_id INTEGER NOT NULL REFERENCES roads(id) ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    start_m REAL, end_m REAL,
    geometry TEXT NOT NULL,
    attributes TEXT DEFAULT '{}',
    coded INTEGER DEFAULT 0,
    coded_by TEXT,
    treatments TEXT DEFAULT '[]',
    ai_status TEXT DEFAULT 'yoq',
    ai_result TEXT,
    notes TEXT,
    updated_at TEXT
);
CREATE INDEX IF NOT EXISTS ix_sections_road ON sections(road_id, seq);
CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER NOT NULL REFERENCES sections(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,            -- 'sign' (yoʻl belgisi) yoki 'marking' (yotiq chiziq)
    code TEXT NOT NULL,            -- YHQ 2022 dagi raqam, masalan 1.20 yoki 1.14.1
    status TEXT DEFAULT 'present', -- present (bor) / missing (boʻlishi kerak, lekin yoʻq)
    data TEXT DEFAULT '{}',        -- oʻlchovlar: balandlik, masofa, koʻrinish, holat va h.k.
    updated_at TEXT
);
CREATE INDEX IF NOT EXISTS ix_devices_section ON devices(section_id);
CREATE TABLE IF NOT EXISTS field_points (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    road_id INTEGER NOT NULL REFERENCES roads(id) ON DELETE CASCADE,
    section_id INTEGER REFERENCES sections(id) ON DELETE SET NULL,
    data TEXT DEFAULT '{}',        -- Yoʻlnazar Dala nuqtasi: vaqt, joy, nuqson belgilari, oʻlchovlar
    photo_path TEXT,
    created_at TEXT
);
CREATE INDEX IF NOT EXISTS ix_field_points_road ON field_points(road_id);
"""


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def _now():
    return datetime.now().isoformat(timespec="seconds")


def create_road(name, city, source, sections, is_sample=False, base_attrs=None, notes=None):
    con = connect()
    with con:
        cur = con.execute(
            "INSERT INTO roads(name, city, source, is_sample, notes, created_at) VALUES (?,?,?,?,?,?)",
            (name, city, source, int(is_sample), notes, _now()))
        rid = cur.lastrowid
        for i, s in enumerate(sections, start=1):
            attrs = dict(base_attrs or {})
            attrs.update(s.get("attributes", {}))
            con.execute(
                "INSERT INTO sections(road_id, seq, start_m, end_m, geometry, attributes, coded, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (rid, i, s["start_m"], s["end_m"], json.dumps(s["coords"]), json.dumps(attrs, ensure_ascii=False),
                 int(s.get("coded", 0)), _now()))
    con.close()
    return rid


def list_roads():
    con = connect()
    rows = con.execute(
        "SELECT r.*, COUNT(s.id) AS n_sections, COALESCE(SUM(s.coded),0) AS n_coded, "
        "COALESCE(MAX(s.end_m),0) AS length_m FROM roads r LEFT JOIN sections s ON s.road_id=r.id "
        "GROUP BY r.id ORDER BY r.id").fetchall()
    con.close()
    return [_localise(dict(r)) for r in rows]


def _localise(r):
    """Namuna yoʻl nomini va manba turini joriy tilda koʻrsatadi (bazadagi qiymat oʻzgarmaydi)."""
    if r.get("is_sample"):
        r["name"] = t("sample_road_name")
        r["city"] = t("sample_road_city")
    src = r.get("source") or ""
    head, _, tail = src.partition(": ")
    if head in SOURCE_KEYS:
        r["source"] = t(SOURCE_KEYS[head]) + (f": {tail}" if tail else "")
    return r


def get_road(road_id):
    con = connect()
    r = con.execute("SELECT * FROM roads WHERE id=?", (road_id,)).fetchone()
    con.close()
    return _localise(dict(r)) if r else None


def delete_road(road_id):
    con = connect()
    with con:
        con.execute("DELETE FROM devices WHERE section_id IN (SELECT id FROM sections WHERE road_id=?)", (road_id,))
        con.execute("DELETE FROM sections WHERE road_id=?", (road_id,))
        con.execute("DELETE FROM field_points WHERE road_id=?", (road_id,))
        con.execute("DELETE FROM roads WHERE id=?", (road_id,))
    con.close()
    shutil.rmtree(field_photo_dir(road_id), ignore_errors=True)


def _section_row(r):
    d = dict(r)
    d["geometry"] = json.loads(d["geometry"])
    d["attributes"] = json.loads(d["attributes"] or "{}")
    d["treatments"] = json.loads(d["treatments"] or "[]")
    d["ai_result"] = json.loads(d["ai_result"]) if d.get("ai_result") else None
    return d


def get_sections(road_id):
    con = connect()
    rows = con.execute("SELECT * FROM sections WHERE road_id=? ORDER BY seq", (road_id,)).fetchall()
    con.close()
    return [_section_row(r) for r in rows]


def get_section(section_id):
    con = connect()
    r = con.execute("SELECT * FROM sections WHERE id=?", (section_id,)).fetchone()
    con.close()
    return _section_row(r) if r else None


def save_section_attributes(section_id, attrs, coded=True, coded_by=None, notes=None):
    con = connect()
    with con:
        con.execute("UPDATE sections SET attributes=?, coded=?, coded_by=?, notes=?, updated_at=? WHERE id=?",
                    (json.dumps(attrs, ensure_ascii=False), int(coded), coded_by, notes, _now(), section_id))
    con.close()


def save_treatments(section_id, cm_ids):
    con = connect()
    with con:
        con.execute("UPDATE sections SET treatments=?, updated_at=? WHERE id=?",
                    (json.dumps(list(cm_ids)), _now(), section_id))
    con.close()


def save_ai_result(section_id, status, result):
    """AI moduli natijasini saqlash uchun (keyingi bosqich)."""
    con = connect()
    with con:
        con.execute("UPDATE sections SET ai_status=?, ai_result=?, updated_at=? WHERE id=?",
                    (status, json.dumps(result, ensure_ascii=False), _now(), section_id))
    con.close()


# ---- Yoʻl belgilari va chiziqlari (inventarizatsiya) ----

def _device_row(r):
    d = dict(r)
    d["data"] = json.loads(d.get("data") or "{}")
    return d


def add_device(section_id, kind, code, status="present", data=None):
    con = connect()
    with con:
        cur = con.execute("INSERT INTO devices(section_id, kind, code, status, data, updated_at) VALUES (?,?,?,?,?,?)",
                          (section_id, kind, code, status, json.dumps(data or {}, ensure_ascii=False), _now()))
        did = cur.lastrowid
    con.close()
    return did


def update_device(device_id, status, data):
    con = connect()
    with con:
        con.execute("UPDATE devices SET status=?, data=?, updated_at=? WHERE id=?",
                    (status, json.dumps(data or {}, ensure_ascii=False), _now(), device_id))
    con.close()


def delete_device(device_id):
    con = connect()
    with con:
        con.execute("DELETE FROM devices WHERE id=?", (device_id,))
    con.close()


def section_devices(section_id):
    con = connect()
    rows = con.execute("SELECT * FROM devices WHERE section_id=? ORDER BY kind, id", (section_id,)).fetchall()
    con.close()
    return [_device_row(r) for r in rows]


def road_devices(road_id):
    """Yoʻldagi barcha belgi va chiziqlar, boʻlak raqami va boshlanish masofasi bilan."""
    con = connect()
    rows = con.execute(
        "SELECT d.*, s.seq AS seq, s.start_m AS section_start_m, s.end_m AS section_end_m FROM devices d "
        "JOIN sections s ON s.id=d.section_id WHERE s.road_id=? ORDER BY s.seq, d.kind, d.id", (road_id,)).fetchall()
    con.close()
    return [_device_row(r) for r in rows]


# ---- Yoʻlnazar Dala (telefon ilovasi) nuqtalari ----

def field_photo_dir(road_id):
    return DB_PATH.parent / "field_photos" / str(int(road_id))


def add_field_points(road_id, items, photos=None):
    """items: [(section_id yoki None, nuqta dict)]. Rasmlar data/field_photos/<road_id>/ ga yoziladi."""
    photos = photos or {}
    pdir = field_photo_dir(road_id)
    con = connect()
    with con:
        for section_id, p in items:
            path = None
            name = p.get("photo") or ""
            if name in photos:
                pdir.mkdir(parents=True, exist_ok=True)
                safe = re.sub(r"[^A-Za-z0-9_.-]", "_", name.rsplit("/", 1)[-1])
                fp = pdir / safe
                fp.write_bytes(photos[name])
                path = str(fp)
            data = {k: v for k, v in p.items() if k not in ("section_index",)}
            con.execute("INSERT INTO field_points(road_id, section_id, data, photo_path, created_at) VALUES (?,?,?,?,?)",
                        (road_id, section_id, json.dumps(data, ensure_ascii=False), path, _now()))
    con.close()


def road_field_points(road_id):
    con = connect()
    rows = con.execute("SELECT * FROM field_points WHERE road_id=? ORDER BY id", (road_id,)).fetchall()
    con.close()
    out = []
    for r in rows:
        d = dict(r)
        d["data"] = json.loads(d.get("data") or "{}")
        out.append(d)
    return out
