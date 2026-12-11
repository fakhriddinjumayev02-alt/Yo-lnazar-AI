import folium
import streamlit as st
from streamlit_folium import st_folium

from yolnazar import ui
from yolnazar.analysis import road_results
from yolnazar.i18n import t
from yolnazar.scoring import STAR_COLORS, star_label

road_id = ui.setup("nav_map", "map_subtitle")
ui.placeholder_banner()
if road_id is None:
    st.stop()

c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
with c1:
    group = ui.group_select()
with c2:
    planned = st.toggle(t("with_planned"), help=t("with_planned_help"))
st.markdown(ui.legend_html(), unsafe_allow_html=True)


df = road_results(road_id, with_treatments=planned)
all_pts = [p for g in df["geometry"] for p in g]
center = [sum(p[0] for p in all_pts) / len(all_pts), sum(p[1] for p in all_pts) / len(all_pts)]
m = folium.Map(location=center, zoom_start=15, tiles="OpenStreetMap", control_scale=True, prefer_canvas=True)
for _, r in df.iterrows():
    stars = r[f"{group}_stars"]
    stars = None if stars != stars or stars is None else int(stars)
    score = r[f"{group}_score"]
    tip = f"#{r['seq']} · {star_label(stars)}"
    if score == score and score is not None:
        tip += f" · {t('score_short')} {score:.1f}"
    if not r["coded"]:
        tip += f" · {t('not_coded')}"
    folium.PolyLine(r["geometry"], color=STAR_COLORS[stars], weight=9, opacity=0.92, tooltip=tip,
                    dash_array=None if r["coded"] else "6,8").add_to(m)
m.fit_bounds([[min(p[0] for p in all_pts), min(p[1] for p in all_pts)],
              [max(p[0] for p in all_pts), max(p[1] for p in all_pts)]])
out = st_folium(m, height=540, width="stretch", returned_objects=["last_object_clicked_tooltip"],
                key="main_map")

tip = (out or {}).get("last_object_clicked_tooltip")
if tip and tip.startswith("#"):
    seq = int(tip[1:].split()[0])
    st.session_state["section_seq"] = seq
    with st.container(border=True):
        st.markdown(f"**{t('selected')}:** {tip}")
        c1, c2 = st.columns(2)
        c1.page_link("pages/tahlil.py", label=t("go_analysis", n=seq), icon="🔍")
        if ui.is_engineer():
            c2.page_link("pages/kodlash.py", label=t("go_coding", n=seq), icon="✏️")
else:
    st.caption(t("map_click_hint"))
st.caption(t("osm_attribution"))
