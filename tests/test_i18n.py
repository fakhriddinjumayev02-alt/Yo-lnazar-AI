"""Har bir t("...") kaliti uchala tilda bormi, tekshiradi."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DYNAMIC = {"role_": ["engineer", "manager"], "fg_": ["likelihood", "severity", "external_flow", "median_traversal"],
           "sub_": ["along", "crossing"]}
DYNAMIC.update({"td_kind_": ["sign", "marking"], "td_sev_": ["high", "medium", "low"],
                "td_cat_": ["placement", "visibility", "condition", "missing", "conflict"],
                "td_src_status_": ["in_force", "cited", "reference"],
                "td_fld_": ["side", "pos_m", "mount", "height_m", "offset_m", "dist_hazard_m", "plate_711",
                            "visibility_m", "obstruction", "obstruction_cause", "condition", "retro_colour",
                            "retro_value", "shown_value", "material", "wear_pct", "width_m", "dash_m", "gap_m",
                            "length_m", "crossing_width_m", "ref_type", "ref_dist_m", "night_visible", "notes"]})
EXTRA = ["app_title", "app_subtitle", "road_user_group", "map_subtitle", "coding_subtitle", "analysis_subtitle",
         "add_road_subtitle", "report_subtitle", "settings_subtitle", "signs_subtitle"]


def used_keys():
    keys = set(EXTRA)
    for p in list(ROOT.glob("*.py")) + list((ROOT / "pages").glob("*.py")) + list((ROOT / "yolnazar").rglob("*.py")):
        for k in re.findall(r"\bt\(\s*f?[\"']([A-Za-z0-9_{}]+)[\"']", p.read_text(encoding="utf-8")):
            k = re.sub(r"\{.*?\}$", "", k)
            if k in DYNAMIC:
                keys |= {k + s for s in DYNAMIC[k]}
            else:
                keys.add(k)
    return keys


def test_all_keys_in_all_languages():
    keys = used_keys()
    for lang in ("uz", "en", "ru"):
        data = json.loads((ROOT / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
        missing = sorted(k for k in keys if k not in data)
        assert not missing, f"{lang}: {missing}"


def test_same_placeholders():
    data = {l: json.loads((ROOT / "locales" / f"{l}.json").read_text(encoding="utf-8")) for l in ("uz", "en", "ru")}
    for k, v in data["uz"].items():
        ph = set(re.findall(r"\{(\w+)\}", v))
        for l in ("en", "ru"):
            assert set(re.findall(r"\{(\w+)\}", data[l][k])) == ph, (l, k)
