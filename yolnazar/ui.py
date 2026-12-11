"""Streamlit sahifalari uchun umumiy yordamchilar: til, rol, uslub (CSS), kartalar, diagrammalar."""
from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from . import db
from .i18n import LANGUAGES, L, get_lang, set_lang, t
from .scoring import STAR_COLORS, placeholder_status, road_users

ROLE_ENGINEER = "engineer"
ROLE_MANAGER = "manager"

CSS = """
<style>
:root { --yn-blue:#1f4e79; --yn-blue2:#2e6da4; --yn-bg:#f3f6fa; --yn-border:#dde4ee; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px; }
h1, h2, h3 { color: #13304d; letter-spacing: -0.01em; }
.yn-header { background: linear-gradient(120deg, var(--yn-blue) 0%, var(--yn-blue2) 100%); color: #fff;
  border-radius: 14px; padding: 18px 22px; margin-bottom: 14px; }
.yn-header h1 { color:#fff; font-size: 1.55rem; margin: 0; padding: 0; line-height: 1.25; }
.yn-header p { color: #dbe8f5; margin: 4px 0 0 0; font-size: 0.92rem; }
.yn-card { background:#fff; border:1px solid var(--yn-border); border-radius: 12px; padding: 14px 16px;
  box-shadow: 0 1px 2px rgba(16,40,70,.05); height: 100%; }
.yn-card .lbl { color:#5b6b7d; font-size: 0.8rem; text-transform: uppercase; letter-spacing: .04em; }
.yn-card .val { color:#13304d; font-size: 1.6rem; font-weight: 700; line-height: 1.2; margin-top: 2px; }
.yn-card .sub { color:#5b6b7d; font-size: 0.85rem; }
.yn-chip { display:inline-block; padding: 2px 10px; border-radius: 999px; font-weight: 600;
  font-size: 0.85rem; margin: 2px 4px 2px 0; white-space: nowrap; }
.yn-group { font-weight: 600; color:#13304d; margin-bottom: 4px; }
.yn-note { background: #fff8e1; border: 1px solid #f3d27a; color: #6b5300; border-radius: 10px;
  padding: 8px 12px; font-size: 0.88rem; margin-bottom: 10px; }
.yn-sample { background: #fdecea; border: 1px solid #f5b5ae; color: #8a1c12; border-radius: 10px;
  padding: 6px 12px; font-size: 0.85rem; margin-bottom: 10px; }
.yn-legend { margin: 4px 0 8px 0; }
div[data-testid="stSidebar"] { background: var(--yn-bg); }
div[data-testid="stForm"] { border-radius: 12px; border-color: var(--yn-border); }
div[data-testid="stExpander"] details { border-radius: 10px; }
/* Telefon va tor ekranlar */
@media (max-width: 640px) {
  .block-container { padding-left: .7rem; padding-right: .7rem; padding-top: 1rem; }
  .yn-header { padding: 12px 14px; border-radius: 10px; }
  .yn-header h1 { font-size: 1.2rem; }
  .yn-header p { font-size: 0.82rem; }
  .yn-card { padding: 10px 12px; }
  .yn-card .val { font-size: 1.25rem; }
  iframe[title="streamlit_folium.st_folium"] { height: 380px !important; }
  div[data-testid="stHorizontalBlock"] { gap: .5rem; }
}
</style>
"""


def setup(title_key, subtitle_key=None):
    """Har sahifa boshida: til, rol, CSS, sarlavha va yoʻl tanlash. Tanlangan yoʻl id sini qaytaradi."""
    if "lang" not in st.session_state:
        st.session_state["lang"] = "uz"
    set_lang(st.session_state["lang"])
    st.markdown(CSS, unsafe_allow_html=True)
    road_id = _sidebar()
    sub = t(subtitle_key) if subtitle_key else ""
    st.markdown(f"<div class='yn-header'><h1>{t(title_key)}</h1>"
                + (f"<p>{sub}</p>" if sub else "") + "</div>", unsafe_allow_html=True)
    return road_id


def _sidebar():
    with st.sidebar:
        st.selectbox("🌐 Til / Language / Язык", list(LANGUAGES), format_func=lambda k: LANGUAGES[k], key="lang")
        set_lang(st.session_state["lang"])
        st.radio(t("role"), [ROLE_ENGINEER, ROLE_MANAGER], key="role",
                 format_func=lambda r, lg=get_lang(): t(f"role_{r}", lang=lg), help=t("role_help"))
        roads = db.list_roads()
        if not roads:
            st.info(t("no_roads_yet"))
            return None
        ids = [r["id"] for r in roads]
        names = {r["id"]: f"{r['name']} · {r['length_m'] / 1000:.2f} km" for r in roads}
        cur = st.session_state.get("road_id")
        idx = ids.index(cur) if cur in ids else len(ids) - 1
        rid = st.selectbox(t("road"), ids, index=idx, format_func=lambda i: names[i])
        st.session_state["road_id"] = rid
        road = next(r for r in roads if r["id"] == rid)
        st.progress(road["n_coded"] / max(1, road["n_sections"]),
                    text=t("coded_progress", a=road["n_coded"], b=road["n_sections"]))
        if road["is_sample"]:
            st.markdown(f"<div class='yn-sample'>{t('sample_badge')}</div>", unsafe_allow_html=True)
        st.caption(t("app_version_note"))
        return rid


def is_engineer():
    return st.session_state.get("role", ROLE_ENGINEER) == ROLE_ENGINEER


def placeholder_banner():
    ph = placeholder_status()
    if ph["placeholder"]:
        st.markdown(f"<div class='yn-note'>⚠️ {t('placeholder_banner', n=ph['placeholder'], total=ph['total'])}</div>",
                    unsafe_allow_html=True)


def chip(stars, text=None):
    color = STAR_COLORS.get(stars, STAR_COLORS[None])
    fg = "#ffffff" if stars in (1, 2, None) else "#1a1a1a"
    label = text or (f"{stars} ★" if stars else "—")
    return f"<span class='yn-chip' style='background:{color};color:{fg}'>{label}</span>"


def legend_html():
    parts = [chip(s) for s in (5, 4, 3, 2, 1)] + [chip(None, t("not_rated"))]
    return "<div class='yn-legend'>" + "".join(parts) + "</div>"


def card(label, value, sub=""):
    return (f"<div class='yn-card'><div class='lbl'>{label}</div><div class='val'>{value}</div>"
            + (f"<div class='sub'>{sub}</div>" if sub else "") + "</div>")


def cards(items):
    cols = st.columns(len(items))
    for col, (label, value, sub) in zip(cols, items):
        col.markdown(card(label, value, sub), unsafe_allow_html=True)


def group_select(key="group", label_key="road_user_group"):
    groups = road_users()
    return st.selectbox(t(label_key), list(groups), format_func=lambda g, lg=get_lang(): L(groups[g], lang=lg), key=key)


def star_bar_chart(dist_df, height=70):
    """Bitta guruh uchun yulduzlar boʻyicha km — gorizontal yigʻma chiziq (telefon uchun ham ixcham)."""
    d = dist_df[dist_df["km"] > 0].copy()
    if d.empty:
        return None
    d["star"] = d["stars"].astype(str) + " ★"
    d["order"] = -d["stars"]
    domain = [f"{s} ★" for s in (5, 4, 3, 2, 1)]
    rng = [STAR_COLORS[s] for s in (5, 4, 3, 2, 1)]
    return (alt.Chart(d).mark_bar(height=26, cornerRadius=3)
            .encode(x=alt.X("km:Q", stack="zero", title="km"),
                    color=alt.Color("star:N", scale=alt.Scale(domain=domain, range=rng), legend=None),
                    order=alt.Order("order:Q"),
                    tooltip=[alt.Tooltip("star:N", title="★"), alt.Tooltip("km:Q", format=".2f"),
                             alt.Tooltip("pct:Q", title="%", format=".0f")])
            .properties(height=height))


def df_table(rows):
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
