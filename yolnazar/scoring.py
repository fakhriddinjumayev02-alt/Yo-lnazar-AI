"""Baholash moduli: iRAP yulduzcha reyting metodikasi tuzilishi asosida.

Har bir yoʻl foydalanuvchisi guruhi va avariya turi uchun:
    ball = base x Π(ehtimollik omillari) x Π(ogʻirlik omillari)
           x (harakat tezligi / ref)^daraja x Π(tashqi oqim omillari) x Π(ajratuvchidan oʻtish omillari)
Guruh bali = avariya turlari ballari yigʻindisi. Ball yulduz chegaralari (star_bands.json) boʻyicha
1–5 yulduzga aylantiriladi.

Koeffitsiyentlar config/irap_factors.json faylida turadi. Hozir ular VAQTINCHALIK (placeholder).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import configs
from .i18n import L, t

FACTOR_GROUPS = ["likelihood", "severity", "external_flow", "median_traversal"]

STAR_COLORS = {5: "#007a3d", 4: "#f2c400", 3: "#f28c00", 2: "#d7191c", 1: "#1a1a1a", None: "#9e9e9e"}


def star_label(stars):
    return t("star_n", n=stars) if stars else t("not_rated")


@dataclass
class CrashTypeResult:
    key: str
    label: str
    score: float
    speed_factor: float
    factors: list = field(default_factory=list)  # (guruh, atribut, qiymat, omil)
    subgroup: str | None = None
    placeholder: bool = True


@dataclass
class GroupResult:
    group: str
    label: str
    rated: bool
    score: float | None = None
    stars: int | None = None
    crash_types: list = field(default_factory=list)
    sub_scores: dict = field(default_factory=dict)  # piyoda: {"along": (ball, yulduz)}
    reason: str | None = None
    missing_attrs: list = field(default_factory=list)


def road_users():
    return configs.factors()["road_users"]


def stars_from_score(score, band_set):
    if score is None:
        return None
    upper = configs.bands()["band_sets"][band_set]["upper"]
    for star in ("5", "4", "3", "2"):
        if score < upper[star]:
            return int(star)
    return 1


def _attr_value(attrs, key, missing):
    if key in attrs and attrs[key] not in (None, ""):
        return attrs[key]
    missing.append(key)
    return configs.defaults().get(key)


def _is_rated(rule, attrs, missing):
    if not rule:
        return True
    val = _attr_value(attrs, rule["attr"], missing)
    return val not in rule.get("not_in", [])


def score_group(group_key, attrs):
    cfg = road_users()[group_key]
    fcfg = configs.factors()
    ref = fcfg.get("speed_reference_kmh", 50)
    missing = []
    res = GroupResult(group=group_key, label=L(cfg), rated=True)
    if not _is_rated(cfg.get("rated_if"), attrs, missing):
        res.rated = False
        res.reason = t("not_rated_no_flow")
        return res
    speed = _attr_value(attrs, "operating_speed", missing) or _attr_value(attrs, "speed_limit", missing)
    speed = float(speed)
    total = 0.0
    subs = {}
    for ct_key, ct in cfg["crash_types"].items():
        speed_factor = (speed / ref) ** ct.get("speed_exponent", 1.0)
        value = ct.get("base", 1.0) * speed_factor
        rows = []
        for fg in FACTOR_GROUPS:
            for attr, table in ct.get(fg, {}).items():
                code = _attr_value(attrs, attr, missing)
                f = table.get(str(code))
                if f is None:
                    f = 1.0
                value *= f
                rows.append((fg, attr, code, f))
        ctr = CrashTypeResult(key=ct_key, label=L(ct), score=value, speed_factor=speed_factor,
                              factors=rows, subgroup=ct.get("subgroup"),
                              placeholder=ct.get("status") != "irap")
        res.crash_types.append(ctr)
        total += value
        if ct.get("subgroup"):
            subs[ct["subgroup"]] = subs.get(ct["subgroup"], 0.0) + value
    res.score = total
    res.stars = stars_from_score(total, cfg["band_set"])
    for sub, sc in subs.items():
        band = cfg.get("sub_band_sets", {}).get(sub)
        res.sub_scores[sub] = (sc, stars_from_score(sc, band) if band else None)
    res.missing_attrs = sorted(set(missing))
    return res


def score_section(attrs):
    """Boʻlak atributlaridan barcha guruhlar uchun natija qaytaradi: {guruh: GroupResult}."""
    return {g: score_group(g, attrs or {}) for g in road_users()}


def top_risks(group_result, n=3):
    """Eng katta hissa qoʻshayotgan avariya turlari va ulardagi eng katta omillar."""
    out = []
    if not group_result.rated:
        return out
    cts = sorted(group_result.crash_types, key=lambda c: c.score, reverse=True)
    for ct in cts[:n]:
        if ct.score <= 0:
            continue
        worst = sorted([r for r in ct.factors if r[3] > 1.0], key=lambda r: r[3], reverse=True)[:2]
        out.append((ct, worst))
    return out


def placeholder_status():
    """Qancha avariya turida koeffitsiyent hali vaqtinchalik ekanini qaytaradi."""
    total, ph, items = 0, 0, []
    for gk, g in road_users().items():
        for ck, ct in g["crash_types"].items():
            total += 1
            if ct.get("status") != "irap":
                ph += 1
                items.append((L(g), L(ct)))
    return {"total": total, "placeholder": ph, "items": items,
            "bands_status": configs.bands().get("status"), "bands_source": configs.bands().get("manba")}
