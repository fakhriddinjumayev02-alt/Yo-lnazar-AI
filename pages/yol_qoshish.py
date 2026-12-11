import folium
import streamlit as st
from streamlit_folium import st_folium

from yolnazar import db, geo, ui
from yolnazar.i18n import t
from yolnazar.sample_data import create_sample_road

ui.setup("nav_add_road", "add_road_subtitle")
if not ui.is_engineer():
    st.info(t("engineer_only_add"))
    st.stop()

tab_osm, tab_file, tab_sample, tab_video = st.tabs([t("tab_osm"), t("tab_file"), t("tab_sample"), t("tab_video")])


def preview_and_save(coords, default_name, city, source, hints=None):
    length = geo.line_length(coords)
    secs = geo.split_line(coords)
    st.success(t("line_info", m=f"{length:.0f}", n=len(secs)))
    m = folium.Map(location=coords[len(coords) // 2], zoom_start=15, tiles="OpenStreetMap", prefer_canvas=True)
    for i, s in enumerate(secs):
        folium.PolyLine(s["coords"], color="#1f4e79" if i % 2 == 0 else "#f28c00", weight=7,
                        tooltip=f"#{i + 1}").add_to(m)
    m.fit_bounds([[min(p[0] for p in coords), min(p[1] for p in coords)],
                  [max(p[0] for p in coords), max(p[1] for p in coords)]])
    st_folium(m, height=360, width="stretch", returned_objects=[], key=f"prev_{source}")
    if hints:
        st.caption(t("osm_hints") + ": " + ", ".join(f"{k}={v}" for k, v in hints.items()))
    name = st.text_input(t("road_name"), value=default_name, key=f"name_{source}")
    if st.button(t("save_road"), type="primary", key=f"save_{source}"):
        rid = db.create_road(name, city, source, secs, base_attrs=hints or {})
        st.session_state["road_id"] = rid
        for k in ("osm_ways", "osm_coords"):
            st.session_state.pop(k, None)
        st.success(t("road_saved"))
        st.page_link("pages/kodlash.py", label=t("nav_coding") + " →", icon="✏️")


with tab_osm:
    st.markdown(t("osm_intro"))
    c1, c2 = st.columns(2)
    street = c1.text_input(t("street_name"), placeholder=t("street_placeholder"))
    city = c2.text_input(t("city_name"), value="Toshkent", help=t("city_help"))
    if st.button(t("osm_search"), disabled=not street, type="primary"):
        with st.spinner(t("osm_loading")):
            try:
                st.session_state["osm_ways"] = geo.fetch_osm_ways(street, city)
                st.session_state["osm_query"] = (street, city)
            except Exception as e:  # noqa: BLE001
                st.error(t("osm_error", e=e))
    ways = st.session_state.get("osm_ways")
    if ways is not None:
        if not ways:
            st.warning(t("osm_nothing"))
        else:
            st.write(t("osm_found", n=len(ways)))
            options = {w["id"]: f"{w['name']} · {w['highway']} · {w['length_m']:.0f} m · id {w['id']}" for w in ways}
            chosen = st.multiselect(t("osm_pick"), list(options), default=list(options),
                                    format_func=lambda i: options[i])
            sel = [w for w in ways if w["id"] in chosen]
            if sel:
                coords = geo.chain_lines([w["coords"] for w in sel])
                st.caption(t("osm_chain_note"))
                if len(coords) >= 2:
                    q = st.session_state.get("osm_query", ("", ""))
                    preview_and_save(coords, sel[0]["name"] or q[0], q[1], "OpenStreetMap", geo.osm_hints(sel))

with tab_file:
    st.markdown(t("file_intro"))
    up = st.file_uploader(t("file"), type=["geojson", "json", "gpx"])
    if up is not None:
        text = up.getvalue().decode("utf-8", errors="replace")
        try:
            coords = geo.parse_gpx(text) if up.name.lower().endswith(".gpx") else geo.parse_geojson(text)
            preview_and_save(coords, up.name.rsplit(".", 1)[0], "", f"fayl: {up.name}")
        except Exception as e:  # noqa: BLE001
            st.error(t("file_error", e=e))

with tab_sample:
    st.markdown(t("sample_intro"))
    if st.button(t("sample_create")):
        rid = create_sample_road()
        st.session_state["road_id"] = rid
        st.rerun()

with tab_video:
    st.info(t("video_next"))

st.divider()
st.markdown(f"#### {t('existing_roads')}")
for r in db.list_roads():
    with st.container(border=True):
        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        c1.markdown(f"**{r['name']}**  \n{r['length_m'] / 1000:.2f} km · {r['n_sections']} · {r['source']}")
        if c2.button(t("delete"), key=f"del_{r['id']}"):
            st.session_state[f"confirm_del_{r['id']}"] = True
        if st.session_state.get(f"confirm_del_{r['id']}"):
            st.warning(t("delete_confirm", name=r["name"]))
            if st.button(t("delete_yes"), key=f"del_yes_{r['id']}"):
                db.delete_road(r["id"])
                st.session_state.pop(f"confirm_del_{r['id']}", None)
                st.session_state.pop("road_id", None)
                st.rerun()
