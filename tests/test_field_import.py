"""Yoʻlnazar Dala ZIP importi: telefon ilovasi chiqargan haqiqiy namuna fayl bilan tekshiriladi."""
import io
import json
import zipfile
from pathlib import Path

import pytest

from yolnazar import field_import as fi

SAMPLE = Path(__file__).parent / "data" / "yolnazar_dala_namuna.zip"


def test_read_sample_zip():
    s = fi.read_zip(SAMPLE.read_bytes())
    assert s["manifest"]["format"] == "yolnazar-field"
    assert s["manifest"]["survey"]["sample"] is True
    assert len(s["points"]) == 14
    assert len(s["track"]) > 100
    assert s["curves"] and s["curves"][0]["min_radius_m"] < 200
    assert all(p["photo"] in s["photos"] for p in s["points"] if p.get("photo"))
    assert sum(len(p["measures"]) for p in s["points"]) >= 10


def test_build_road_and_suggestions():
    s = fi.read_zip(SAMPLE.read_bytes())
    sections, points = fi.build_road(s)
    assert 14 <= len(sections) <= 17                      # ~1,5 km iz → 100 m boʻlaklar
    assert all(p["section_index"] is not None for p in points)
    sugg = {a: v for sec in sections for a, v in sec["suggested"].items()}
    assert sugg["lane_width"]["code"] == "wide"          # 3,51 m ruletka bilan
    assert sugg["lanes"]["code"] == "2"
    assert sugg["shoulder_paved"]["code"] == "narrow"    # 0,46 m
    assert sugg["curvature"]["code"] == "very_sharp"     # R ≈ 143 m (namunada 160 m)
    assert "road_condition" in sugg                      # chuqurcha jiddiyligi 3
    note = fi.section_note(sections[0]["suggested"], lambda k: "Dala:")
    assert note.startswith("Dala:") and "lane_width=wide" in note


@pytest.mark.parametrize("fn,val,code", [
    (fi.code_lane_width, 3.3, "wide"), (fi.code_lane_width, 3.0, "medium"), (fi.code_lane_width, 2.5, "narrow"),
    (fi.code_shoulder_paved, 0.0, "none"), (fi.code_shoulder_paved, 0.8, "narrow"), (fi.code_shoulder_paved, 2.0, "medium"),
    (fi.code_shoulder_paved, 3.0, "wide"), (fi.code_roadside_distance, 0.5, "0_1"), (fi.code_roadside_distance, 7, "5_10"),
    (fi.code_roadside_distance, 12, "10p"), (fi.code_lanes, 6, "4"), (fi.code_curvature, 150, "very_sharp"),
    (fi.code_curvature, 300, "sharp"), (fi.code_curvature, 800, None),
])
def test_codes(fn, val, code):
    assert fn(val) == code


def _zip(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, d in files.items():
            z.writestr(n, d)
    return b.getvalue()


def test_errors():
    with pytest.raises(fi.FieldImportError, match="not_zip"):
        fi.read_zip(b"salom")
    with pytest.raises(fi.FieldImportError, match="no_manifest"):
        fi.read_zip(_zip({"a.txt": "x"}))
    with pytest.raises(fi.FieldImportError, match="wrong_format"):
        fi.read_zip(_zip({"x/manifest.json": json.dumps({"format": "boshqa"})}))
    s = fi.read_zip(_zip({"x/manifest.json": json.dumps({"format": "yolnazar-field", "format_version": 1})}))
    with pytest.raises(fi.FieldImportError, match="no_track"):
        fi.build_road(s)


def test_save_to_db(tmp_path, monkeypatch):
    from yolnazar import db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    s = fi.read_zip(SAMPLE.read_bytes())
    sections, points = fi.build_road(s)
    rid = db.create_road("Sinov", "Samarqand", "dala: x.zip",
                         [{"start_m": x["start_m"], "end_m": x["end_m"], "coords": x["coords"],
                           "attributes": {a: v["code"] for a, v in x["suggested"].items()}} for x in sections])
    rows = db.get_sections(rid)
    db.add_field_points(rid, [(rows[p["section_index"]]["id"], p) for p in points], s["photos"])
    fps = db.road_field_points(rid)
    assert len(fps) == 14 and all(Path(f["photo_path"]).exists() for f in fps)
    assert rows[0]["attributes"]["lane_width"] == "wide" and rows[0]["coded"] == 0
    db.delete_road(rid)
    assert not db.road_field_points(rid) and not db.field_photo_dir(rid).exists()
