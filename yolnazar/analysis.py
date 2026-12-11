"""Yoʻl boʻyicha umumiy hisob-kitoblar (xarita, panel va hisobot uchun)."""
from __future__ import annotations

import pandas as pd

from . import configs, db
from .countermeasures import apply_many, by_id, recommend
from .i18n import L
from .scoring import road_users, score_section


def road_results(road_id, with_treatments=False):
    """Har bir boʻlak va guruh uchun natijalar jadvali (pandas DataFrame)."""
    rows = []
    for s in db.get_sections(road_id):
        attrs = s["attributes"]
        if with_treatments and s["treatments"]:
            attrs = apply_many(s["treatments"], attrs)
        res = score_section(attrs) if s["coded"] else None
        row = {"section_id": s["id"], "seq": s["seq"], "start_m": s["start_m"], "end_m": s["end_m"],
               "length_m": s["end_m"] - s["start_m"], "coded": bool(s["coded"]),
               "treatments": s["treatments"], "geometry": s["geometry"]}
        for g in road_users():
            gr = res[g] if res else None
            row[f"{g}_score"] = gr.score if gr and gr.rated else None
            row[f"{g}_stars"] = gr.stars if gr and gr.rated else None
        rows.append(row)
    return pd.DataFrame(rows)


def star_distribution(df, group):
    """Guruh boʻyicha yulduzlar taqsimoti: km va foiz."""
    col = f"{group}_stars"
    out = []
    rated = df[df[col].notna()]
    total = rated["length_m"].sum()
    for star in (5, 4, 3, 2, 1):
        km = rated.loc[rated[col] == star, "length_m"].sum() / 1000
        pct = (km * 1000 / total * 100) if total else 0
        out.append({"stars": star, "km": round(km, 2), "pct": round(pct, 1)})
    unrated_km = df.loc[df[col].isna(), "length_m"].sum() / 1000
    return pd.DataFrame(out), round(unrated_km, 2)


def worst_sections(df, group, n=10):
    col = f"{group}_score"
    return df[df[col].notna()].sort_values(col, ascending=False).head(n)


def road_recommendations(road_id, top_sections=10, per_section=3):
    """Eng xavfli boʻlaklar uchun tavsiyalar (barcha guruhlar boʻyicha eng yomon yulduz asosida)."""
    sections = [s for s in db.get_sections(road_id) if s["coded"]]
    scored = []
    for s in sections:
        res = score_section(s["attributes"])
        worst = min([r.stars for r in res.values() if r.rated and r.stars] or [5])
        total_rel = sum((r.score or 0) for r in res.values() if r.rated)
        scored.append((worst, -total_rel, s, res))
    scored.sort(key=lambda x: (x[0], x[1]))
    out = []
    for worst, _, s, res in scored[:top_sections]:
        recs = recommend(s["attributes"], top=per_section)
        out.append({"section": s, "results": res, "worst_star": worst, "recs": recs})
    return out


def treatment_cost(cm_ids, length_m=100):
    """Tanlangan choralar narxi (soʻm). Narx kiritilmagan bo'lsa None."""
    total, missing = 0.0, []
    for cid in cm_ids:
        cm = by_id(cid)
        if not cm:
            continue
        if cm.get("cost_som") is None:
            missing.append(L(cm))
            continue
        qty = (length_m / 100) if cm.get("per_100m") else 1
        total += cm["cost_som"] * qty
    return total, missing


def group_labels():
    return {g: L(v) for g, v in road_users().items()}


def group_short():
    return {g: L(v, "short") for g, v in road_users().items()}


def option_label(key, code):
    return configs.option_label(key, code)
