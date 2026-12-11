"""Baholash, boʻlish va chora modellari uchun oddiy tekshiruvlar."""
import pytest

from yolnazar import configs, countermeasures as cms, geo, scoring
from yolnazar.i18n import set_lang
from yolnazar.sample_data import _PROFILES, _sample_line

PROFILES = [p for _, _, p in _PROFILES]


def test_star_bands_vehicle_occupant():
    # iRAP Fact Sheet 7: 5★ < 2.5, 4★ < 5, 3★ < 12.5, 2★ < 22.5
    band = configs.factors()["road_users"]["vehicle_occupant"].get("band_set", "vehicle_occupant")
    s = lambda x: scoring.stars_from_score(x, band)
    assert (s(1.0), s(3.0), s(6.0), s(15.0), s(30.0)) == (5, 4, 3, 2, 1)


def test_split_line_100m():
    secs = geo.split_line(_sample_line())
    assert len(secs) >= 20
    assert all(abs((s["end_m"] - s["start_m"]) - 100) < 1e-6 for s in secs[:-1])


@pytest.mark.parametrize("lang", ["uz", "en", "ru"])
def test_score_all_profiles(lang):
    set_lang(lang)
    for p in PROFILES:
        attrs = {**configs.defaults(), **p}
        res = scoring.score_section(attrs)
        for g in res.values():
            assert g.label
            if g.rated:
                assert g.score >= 0 and g.stars in (1, 2, 3, 4, 5)


def test_countermeasure_never_worsens():
    attrs = {**configs.defaults(), **PROFILES[0]}
    before = scoring.score_section(attrs)
    for rec in cms.recommend(attrs):
        after = scoring.score_section(cms.apply(rec["cm"], attrs))
        for g, b in before.items():
            if b.rated and after[g].rated:
                assert after[g].score <= b.score + 1e-9
