"""Yoʻlnazar Dala (telefon ilovasi) ZIP faylini import qilish: koʻrib chiqish va yoʻl sifatida saqlash."""
import base64
import hashlib
import io

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from yolnazar import db, field_import as fi, geo, ui
from yolnazar.i18n import fmt_num, t

road_id = ui.setup("nav_field_import", "field_import_subtitle")

SEV_COLOR = {1: "#e0b400", 2: "#f28c00", 3: "#d7261e"}
GRAY = "#7a8798"


def _thumb_b64(jpg: bytes, size=260):
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(jpg))
        im.thumbnail((size, size))
        out = io.BytesIO()
        im.convert("RGB").save(out, "JPEG", quality=70)
        return base64.b64encode(out.getvalue()).decode()
    except Exception:  # noqa: BLE001
        return None


def _color(p):
    return SEV_COLOR.get(int(p.get("severity") or 0), GRAY) if p.get("tags") else GRAY


def _measure_txt(m):
    v = m.get("value")
    u = m.get("unit") or ""
    u = "" if u == "count" else u
    return f"{t('fm_' + m.get('k', ''))}: {v} {u}".strip()


def _map(sections, points, curves, photos, key):
    coords = [c for s in sections for c in s["coords"]] or [(p["lat"], p["lon"]) for p in points if p.get("lat")]
    if not coords:
        st.info(t("fi_no_geo"))
        return
    m = folium.Map(location=coords[len(coords) // 2], zoom_start=16, tiles="OpenStreetMap", prefer_canvas=True)
    for i, s in enumerate(sections):
        folium.PolyLine(s["coords"], color="#1f4e79" if i % 2 == 0 else "#2e6da4", weight=6, opacity=.8,
                        tooltip=t("section_label", n=i + 1, a=f"{s['start_m']:.0f}", b=f"{s['end_m']:.0f}")).add_to(m)
    for c in curves or []:
        seg = [x for s in sections for x in s["coords"]
               if s["start_m"] <= c.get("to_m", 0) and s["end_m"] >= c.get("from_m", 0)]
        if len(seg) > 1:
            folium.PolyLine(seg, color="#f28c00", weight=10, opacity=.55,
                            tooltip=t("fi_curve_tip", r=round(c.get("min_radius_m", 0)))).add_to(m)
    for p in points[:600]:
        if p.get("lat") is None:
            continue
        html = f"<b>#{p.get('no', '')}</b> {p.get('tags_label') or ''}<br>{p.get('time', '')}"
        if p.get("measures"):
            html += "<br>" + "<br>".join(_measure_txt(x) for x in p["measures"])
        img = photos.get(p.get("photo") or "")
        if img and len(points) <= 300:
            b = _thumb_b64(img, 220)
            if b:
                html = f"<img src='data:image/jpeg;base64,{b}' style='width:200px;border-radius:6px'><br>" + html
        folium.CircleMarker((p["lat"], p["lon"]), radius=7, color="#fff", weight=2, fill=True, fill_opacity=.95,
                            fill_color=_color(p), popup=folium.Popup(html, max_width=240)).add_to(m)
    lats = [c[0] for c in coords]
    lons = [c[1] for c in coords]
    m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])
    st_folium(m, height=440, width="stretch", returned_objects=[], key=key)


st.markdown(t("fi_intro"))
up = st.file_uploader(t("fi_upload"), type=["zip"], help=t("fi_upload_help"))

if up is not None:
    data = up.getvalue()
    h = hashlib.sha1(data).hexdigest()
    if st.session_state.get("fi_hash") != h:
        try:
            survey = fi.read_zip(data)
            sections, points = fi.build_road(survey) if len(survey["track"]) >= 2 else ([], survey["points"])
            st.session_state["fi_hash"] = h
            st.session_state["fi_data"] = (survey, sections, points)
            st.session_state.pop("fi_saved", None)
        except fi.FieldImportError as e:
            st.session_state.pop("fi_data", None)
            st.error(t("fi_err_" + str(e)) if str(e) in ("not_zip", "too_big", "no_manifest", "wrong_format",
                                                        "newer_version", "no_track") else t("fi_err_generic", e=e))
        except Exception as e:  # noqa: BLE001
            st.session_state.pop("fi_data", None)
            st.error(t("fi_err_generic", e=e))

got = st.session_state.get("fi_data") if up is not None else None
if got:
    survey, sections, points = got
    man = survey["manifest"]
    sv = man.get("survey", {})
    if sv.get("sample"):
        st.markdown(f"<div class='yn-sample'>{t('fi_sample_note')}</div>", unsafe_allow_html=True)
    n_meas = sum(len(p.get("measures") or []) for p in points)
    n_def = sum(1 for p in points if p.get("tags"))
    ui.cards([
        (t("fi_road"), sv.get("road") or "—", " · ".join(x for x in (sv.get("district"), sv.get("region")) if x)),
        (t("fi_points"), fmt_num(len(points)), t("fi_defects_n", n=n_def)),
        (t("fi_measures"), fmt_num(n_meas), t("fi_curves_n", n=len(survey["curves"]))),
        (t("fi_track"), f"{fmt_num(geo.line_length(survey['track']) / 1000, 2)} km" if len(survey["track"]) > 1 else "—",
         t("fi_sections_n", n=len(sections))),
    ])
    st.caption(t("fi_by", inspector=sv.get("inspector") or "—", org=sv.get("organization") or "—",
                 date=(sv.get("started_at") or man.get("exported_at") or "")[:16].replace("T", " ")))

    tab_map, tab_pts, tab_meas, tab_ph, tab_irap = st.tabs(
        [t("fi_tab_map"), t("fi_tab_points"), t("fi_tab_measures"), t("fi_tab_photos"), t("fi_tab_irap")])
    with tab_map:
        _map(sections, points, survey["curves"], survey["photos"], "fi_map")
        far = [p for p in points if p.get("lat") is not None and p.get("section_index") is None and sections]
        if far:
            st.caption(t("fi_far_points", n=len(far), m=fi.NEAR_M))
    with tab_pts:
        rows = [{t("fi_col_no"): p.get("no"), t("fi_col_time"): (p.get("time") or "")[:19].replace("T", " "),
                 t("fi_col_tags"): p.get("tags_label") or "", t("fi_col_sev"): p.get("severity") or "",
                 t("fi_col_section"): (p["section_index"] + 1) if p.get("section_index") is not None else "",
                 t("fi_col_acc"): p.get("accuracy_m"), t("fi_col_note"): p.get("note") or ""} for p in points]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    with tab_meas:
        mrows = []
        for p in points:
            for m in p.get("measures") or []:
                mrows.append({t("fi_col_no"): p.get("no"), t("fi_col_param"): t("fm_" + m.get("k", "")),
                              t("fi_col_value"): m.get("value"), t("fi_col_unit"): m.get("unit"),
                              t("fi_col_method"): t("fmeth_" + m.get("method", "")),
                              t("fi_col_accuracy"): m.get("acc") or "",
                              t("fi_col_readings"): " | ".join(str(x) for x in m.get("readings") or []),
                              t("fi_col_section"): (p["section_index"] + 1) if p.get("section_index") is not None else ""})
        if mrows:
            st.dataframe(pd.DataFrame(mrows), hide_index=True, width="stretch")
        else:
            st.info(t("fi_no_measures"))
        if survey["curves"]:
            st.markdown("**" + t("fi_curves") + "**")
            st.dataframe(pd.DataFrame([{t("fi_col_from"): round(c.get("from_m", 0)), t("fi_col_to"): round(c.get("to_m", 0)),
                                        t("fi_col_radius"): round(c.get("min_radius_m", 0))} for c in survey["curves"]]),
                         hide_index=True, width="stretch")
        st.caption(t("fi_accuracy_note"))
    with tab_ph:
        shown = [p for p in points if survey["photos"].get(p.get("photo") or "")]
        if not shown:
            st.info(t("fi_no_photos"))
        cols = st.columns(4)
        for i, p in enumerate(shown[:120]):
            with cols[i % 4]:
                st.image(survey["photos"][p["photo"]], caption=f"#{p.get('no')} {p.get('tags_label') or ''}", width="stretch")
        if len(shown) > 120:
            st.caption(t("fi_more_photos", n=len(shown) - 120))
    with tab_irap:
        st.markdown(f"<div class='yn-note'>{t('fi_irap_note')}</div>", unsafe_allow_html=True)
        srows = []
        for i, s in enumerate(sections):
            for attr, sg in s["suggested"].items():
                srows.append({t("fi_col_section"): i + 1, t("fi_col_attr"): attr, t("fi_col_code"): sg["code"],
                              t("fi_col_value"): f"{sg['value']} {sg['unit']}".strip(), t("fi_col_basis"): sg["basis"]})
        if srows:
            st.dataframe(pd.DataFrame(srows), hide_index=True, width="stretch")
        else:
            st.info(t("fi_no_suggestions"))

    st.divider()
    if not ui.is_engineer():
        st.info(t("engineer_only_add"))
    elif not sections:
        st.warning(t("fi_err_no_track"))
    elif st.session_state.get("fi_saved"):
        st.success(t("fi_saved"))
        st.page_link("pages/kodlash.py", label=t("nav_coding") + " →", icon="✏️")
    else:
        c1, c2 = st.columns(2)
        name = c1.text_input(t("road_name"), value=sv.get("road") or up.name.rsplit(".", 1)[0])
        city = c2.text_input(t("city_name"), value=sv.get("district") or sv.get("region") or "")
        use_sugg = st.checkbox(t("fi_apply_suggestions"), value=True, help=t("fi_apply_help"))
        if st.button(t("fi_save"), type="primary"):
            secs = []
            for s in sections:
                attrs = {a: sg["code"] for a, sg in s["suggested"].items()} if use_sugg else {}
                secs.append({"start_m": s["start_m"], "end_m": s["end_m"], "coords": s["coords"], "attributes": attrs})
            rid = db.create_road(name, city, f"dala: {up.name}", secs, is_sample=False,
                                 notes=t("fi_road_note", inspector=sv.get("inspector") or "—", org=sv.get("organization") or "—"))
            saved_secs = db.get_sections(rid)
            for s, row in zip(sections, saved_secs):
                note = fi.section_note(s["suggested"], t)
                if note:
                    db.save_section_attributes(row["id"], row["attributes"], coded=False, notes=note)
            db.add_field_points(rid, [(saved_secs[p["section_index"]]["id"] if p.get("section_index") is not None else None, p)
                                      for p in points], survey["photos"])
            st.session_state["road_id"] = rid
            st.session_state["fi_saved"] = True
            st.rerun()

# Tanlangan yoʻlga oldin import qilingan dala maʼlumotlari
if road_id is not None:
    fps = db.road_field_points(road_id)
    if fps:
        st.divider()
        st.markdown(f"#### {t('fi_existing')}")
        st.caption(t("fi_existing_n", n=len(fps)))
        cols = st.columns(4)
        k = 0
        for fp in fps:
            path = fp.get("photo_path")
            if path and k < 40:
                with cols[k % 4]:
                    st.image(path, caption=f"#{fp['data'].get('no')} {fp['data'].get('tags_label') or ''}", width="stretch")
                k += 1
