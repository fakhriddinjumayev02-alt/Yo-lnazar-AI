"""Belgi va chiziqlar katalogi hamda tekshiruvi."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CAT = json.loads((ROOT / "config" / "traffic_devices.json").read_text(encoding="utf-8"))


def test_catalog_integrity():
    assert len(CAT["signs"]) > 250 and len(CAT["markings"]) > 30
    src = {s["id"] for s in CAT["sources"]}
    codes = {"sign": {s["code"] for s in CAT["signs"]}, "marking": {m["code"] for m in CAT["markings"]}}
    for kind in ("signs", "markings"):
        seen = set()
        for it in CAT[kind]:
            assert it["code"] not in seen, it["code"]
            seen.add(it["code"])
            for lang in ("uz", "en", "ru"):
                assert it[f"label_{lang}"].strip(), (it["code"], lang)
    ids = set()
    for n in CAT["norms"]:
        assert n["id"] not in ids, n["id"]
        ids.add(n["id"])
        assert n["source"] in src, n["id"]
        assert n.get("clause") or n["id"] in ("sg_size",), n["id"]   # VMQ 784: band raqami aniqlanmagan
        for a in n.get("also", []):
            assert a["source"] in src, n["id"]
        for lang in ("uz", "en", "ru"):
            assert n[f"text_{lang}"].strip(), (n["id"], lang)
        sc = n["scope"]
        kinds = ["sign", "marking"] if sc["kind"] == "any" else [sc["kind"]]
        for c in sc.get("codes", []):
            assert any(x == c or x.startswith(c + ".") for k in kinds for x in codes[k]), (n["id"], c)


def test_finding_keys_in_locales():
    text = (ROOT / "yolnazar" / "traffic_devices.py").read_text(encoding="utf-8")
    keys = set(re.findall(r'"(td_[a-z0-9_]+)"', text)) | {"td_f_obs_partial", "td_f_obs_full"}
    from yolnazar.traffic_devices import OPTIONS
    keys |= {f"td_opt_{f}_{c}" for f, cs in OPTIONS.items() for c in cs}
    for lang in ("uz", "en", "ru"):
        data = json.loads((ROOT / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
        assert not sorted(k for k in keys if k not in data), lang


@pytest.fixture()
def road(tmp_path, monkeypatch):
    monkeypatch.setenv("YOLNAZAR_DB", str(tmp_path / "t.db"))
    import importlib
    from yolnazar import settings, db
    importlib.reload(settings)
    importlib.reload(db)
    from yolnazar import sample_data
    importlib.reload(sample_data)
    return db, sample_data.create_sample_road()


def _keys(findings, seq=None):
    return {(f.seq, f.code, f.key) for f in findings if seq is None or f.seq == seq}


def test_sample_audit_finds_planted_errors(road):
    from yolnazar import traffic_devices as td
    db, rid = road
    findings, devs = td.audit_road(rid)
    k = _keys(findings)
    assert (6, "1.12", "td_f_stop_short") in k            # toʻxtash chizigʻi svetoforga juda yaqin
    assert (6, "1.14.1", "td_f_cross_width") in k         # oʻtish joyi tor
    assert (6, "5.16.1", "td_f_cross_edge") in k
    assert (10, "1.21", "td_f_need") in k                 # maktab zonasida belgi yoʻq
    assert (10, "3.24", "td_c_speed") in k                # belgidagi tezlik boʻlakka mos emas
    assert (15, "2.1", "td_c_priority") in k
    assert (15, "2.4", "td_f_damaged") in k
    assert (20, "1.11.1", "td_f_adv_short") in k
    assert (20, "1.11.1", "td_f_vis_stop") in k           # 80 km/soatda koʻrinish masofasi yetmaydi
    assert (21, "1.31.1", "td_f_chevron_few") in k
    assert (22, "3.20", "td_f_cluster") in k
    assert (1, "1.5", "td_f_night") in k
    # koʻrikdan oʻtmagan boʻlakda «yetishmaydi» chiqmaydi
    assert not [f for f in findings if f.seq == 7]
    for f in findings:
        for lang in ("uz", "en", "ru"):
            msg = f.message(lang)
            assert msg and not msg.startswith("td_"), (f.key, lang)


def test_good_values_pass(road):
    from yolnazar import traffic_devices as td
    sec = {"seq": 1, "coded": 1, "attributes": {"area_type": "rural", "speed_limit": 80}}
    dev = {"kind": "sign", "code": "1.11.1", "status": "present",
           "data": {"mount": "side", "height_m": 2.0, "offset_m": 1.0, "dist_hazard_m": 200, "visibility_m": 160,
                    "condition": "good", "retro_colour": "white", "retro_value": 60}}
    assert td.check_device(dev, sec["attributes"]) == []
    dev["data"]["dist_hazard_m"] = 60
    dev["data"]["plate_711"] = True          # 7.1.1 lavhasi bilan boshqa masofa ruxsat
    assert td.check_device(dev, sec["attributes"]) == []


def test_norms_prefix_matching():
    from yolnazar import traffic_devices as td
    ids = {n["id"] for n in td.norms_for("sign", "1.11.1")}
    assert "w_advance" in ids and "w_bend" in ids
    assert "w_advance" not in {n["id"] for n in td.norms_for("sign", "1.31.1")}
    assert td.stopping_distance(70) == 150 and td.stopping_distance(60) == 85
