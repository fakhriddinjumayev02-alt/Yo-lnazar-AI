import streamlit as st

from yolnazar import db, ui
from yolnazar.analysis import group_labels, road_results, star_distribution
from yolnazar.i18n import t

road_id = ui.setup("app_title", "app_subtitle")
ui.placeholder_banner()

if road_id is None:
    st.markdown(f"#### {t('how_to_start')}")
    st.markdown(f"1. {t('start_step1')}\n2. {t('start_step2')}\n3. {t('start_step3')}")
    st.page_link("pages/yol_qoshish.py", label=t("nav_add_road") + " →", icon="➕")
    st.stop()

road = db.get_road(road_id)
df = road_results(road_id)
labels = group_labels()
length_km = df["length_m"].sum() / 1000
coded = int(df["coded"].sum())
low_km = df.loc[df["vehicle_occupant_stars"].isin([1, 2]), "length_m"].sum() / 1000
ui.cards([
    (t("kpi_length"), f"{length_km:.2f} km", ""),
    (t("kpi_sections"), str(len(df)), t("kpi_sections_sub")),
    (t("kpi_coded"), f"{coded} / {len(df)}", f"{coded / max(1, len(df)) * 100:.0f}%"),
    (t("kpi_low_star"), f"{low_km:.2f} km", t("kpi_low_star_sub")),
])

st.markdown(f"### {t('star_distribution')}")
st.markdown(ui.legend_html(), unsafe_allow_html=True)
left, right = st.columns(2)
for i, (g, label) in enumerate(labels.items()):
    dist, unrated = star_distribution(df, g)
    with (left if i % 2 == 0 else right):
        with st.container(border=True):
            st.markdown(f"<div class='yn-group'>{label}</div>", unsafe_allow_html=True)
            chart = ui.star_bar_chart(dist)
            if chart is None:
                st.caption(t("no_rated_sections"))
                continue
            st.altair_chart(chart, width="stretch")
            chips = "".join(ui.chip(int(r["stars"]), f"{int(r['stars'])}★ · {r['pct']:.0f}%")
                            for _, r in dist.iterrows() if r["km"] > 0)
            st.markdown(chips, unsafe_allow_html=True)
            if unrated:
                st.caption(t("unrated_km", km=f"{unrated:.2f}"))

st.markdown(f"### {t('top_risky')}")
tabs = st.tabs([labels[g] for g in labels])
for tab, g in zip(tabs, labels):
    with tab:
        col = f"{g}_score"
        w = df[df[col].notna()].sort_values(col, ascending=False).head(5)
        if w.empty:
            st.caption(t("no_rated_sections"))
            continue
        ui.df_table([{t("col_section"): r["seq"], t("col_range_m"): f"{r['start_m']:.0f}–{r['end_m']:.0f}",
                      t("col_score"): round(r[col], 1), t("col_stars"): "★" * int(r[f"{g}_stars"])}
                     for _, r in w.iterrows()])
st.page_link("pages/xarita.py", label=t("open_map") + " →", icon="🗺️")
