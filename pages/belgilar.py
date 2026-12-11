"""Yoʻl belgilari va yotiq chiziqlar: roʻyxatga olish, tekshiruv, katalog va manbalar."""
import pandas as pd
import streamlit as st

from yolnazar import db, ui
from yolnazar import traffic_devices as td
from yolnazar.i18n import L, get_lang, t

road_id = ui.setup("nav_signs", "signs_subtitle")
lang = get_lang()

tab_inv, tab_road, tab_cat, tab_src = st.tabs([t("td_tab_inventory"), t("td_tab_road"), t("td_tab_catalog"),
                                               t("td_tab_sources")])

SIGN_FIELDS = ["side", "pos_m", "mount", "height_m", "offset_m", "dist_hazard_m", "plate_711", "visibility_m",
               "obstruction", "obstruction_cause", "condition", "retro_colour", "retro_value", "shown_value"]
MARK_FIELDS = ["side", "pos_m", "material", "condition", "wear_pct", "width_m", "dash_m", "gap_m", "length_m",
               "crossing_width_m", "ref_type", "ref_dist_m", "retro_value", "night_visible", "visibility_m",
               "obstruction", "obstruction_cause"]
NUM_FIELDS = {"pos_m", "height_m", "offset_m", "dist_hazard_m", "visibility_m", "retro_value", "shown_value",
              "wear_pct", "width_m", "dash_m", "gap_m", "length_m", "crossing_width_m", "ref_dist_m"}


def fld(name):
    return t("td_fld_" + name)


def sev_label(s):
    return f"{td.SEV_ICON[s]} " + t("td_sev_" + s)


def findings_rows(findings, with_section=True):
    rows = []
    for f in findings:
        r = {}
        if with_section:
            r[t("td_col_section")] = f.seq
        r[t("td_col_item")] = td.item_label(f.kind, f.code) if f.kind and f.code else "—"
        r[t("td_col_severity")] = sev_label(f.severity)
        r[t("td_col_category")] = t("td_cat_" + f.category)
        r[t("td_col_issue")] = f.message()
        r[t("td_col_norm")] = f.ref() or "—"
        rows.append(r)
    return rows


def device_summary(d):
    data = d.get("data") or {}
    keys = SIGN_FIELDS if d["kind"] == "sign" else MARK_FIELDS
    parts = []
    for k in keys:
        v = data.get(k)
        if v in (None, "", False):
            continue
        if k in td.OPTIONS:
            v = td.opt_label(k, v)
        elif v is True:
            v = "✓"
        parts.append(f"{fld(k)}: {v}")
    return "; ".join(parts)


def item_picker(kind, key):
    groups = td.groups()
    its = td.items(kind)
    if kind == "sign":
        g = st.selectbox(t("td_group"), list(groups), format_func=lambda k, lg=lang: f"{k}. {L(groups[k], lang=lg)}",
                         key=f"{key}_grp")
        its = [x for x in its if x["group"] == g]
    codes = [x["code"] for x in its]
    return st.selectbox(t("td_code"), codes, format_func=lambda c, k=kind: td.item_label(k, c), key=f"{key}_code")


def norms_block(kind, code):
    ns = td.norms_for(kind, code)
    if not ns:
        st.caption(t("td_no_norms"))
        return
    for n in ns:
        st.markdown(f"- {L(n, 'text')} *({td.norm_ref(n)})*")


# ---------------------------------------------------------------- 1. Boʻlak
with tab_inv:
    if road_id is None:
        st.info(t("td_need_road"))
    else:
        sections = db.get_sections(road_id)
        seqs = [s["seq"] for s in sections]
        by_seq = {s["seq"]: s for s in sections}
        cur = st.session_state.get("section_seq", seqs[0])
        seq = st.selectbox(t("section"), seqs, index=seqs.index(cur) if cur in seqs else 0,
                           format_func=lambda q, lg=lang: t("section_label", lang=lg, n=q,
                                                            a=f"{by_seq[q]['start_m']:.0f}",
                                                            b=f"{by_seq[q]['end_m']:.0f}"),
                           key="td_section")
        st.session_state["section_seq"] = seq
        sec = by_seq[seq]
        devs = db.section_devices(sec["id"])
        st.caption(t("td_intro"))
        if not sec["coded"]:
            st.warning(t("td_not_coded"))

        st.markdown(f"#### {t('td_inv_title')}")
        if not devs:
            st.info(t("td_not_inspected"))
        else:
            ui.df_table([{t("td_col_item"): td.item_label(d["kind"], d["code"]),
                          t("td_col_kind"): t("td_kind_" + d["kind"]),
                          t("td_col_status"): td.opt_label("status", d["status"]),
                          t("td_col_details"): device_summary(d)} for d in devs])

        st.markdown(f"#### {t('td_findings_title')}")
        found = td.audit_section(sec, devs)
        if devs and not found:
            st.success(t("td_no_findings"))
        elif found:
            ui.df_table(findings_rows(found, with_section=False))

        if ui.is_engineer():
            with st.expander(t("td_add_title"), expanded=not devs):
                kind = st.radio(t("td_kind"), list(td.KINDS), horizontal=True,
                                format_func=lambda k, lg=lang: t("td_kind_" + k, lang=lg), key="td_kind_pick")
                code = item_picker(kind, "td_add")
                with st.popover(t("td_norms_for_item")):
                    norms_block(kind, code)
                with st.form("td_add_form", clear_on_submit=True):
                    status = st.radio(t("td_col_status"), td.OPTIONS["status"], horizontal=True,
                                      format_func=lambda v, lg=lang: td.opt_label("status", v, lang=lg))
                    st.caption(t("td_form_hint"))
                    vals = {}
                    cols = st.columns(3)
                    for i, k in enumerate(SIGN_FIELDS if kind == "sign" else MARK_FIELDS):
                        c = cols[i % 3]
                        if k in td.OPTIONS:
                            opts = [""] + td.OPTIONS[k]
                            vals[k] = c.selectbox(fld(k), opts, key=f"td_f_{k}",
                                                  format_func=lambda v, kk=k, lg=lang: "—" if v == ""
                                                  else td.opt_label(kk, v, lang=lg))
                        elif k == "plate_711":
                            vals[k] = c.checkbox(fld(k), key=f"td_f_{k}")
                        else:
                            vals[k] = c.number_input(fld(k), value=None, min_value=0.0, step=0.1, key=f"td_f_{k}")
                    vals["notes"] = st.text_input(fld("notes"))
                    if st.form_submit_button(t("td_add_btn"), type="primary"):
                        data = {k: v for k, v in vals.items() if v not in (None, "", False)}
                        db.add_device(sec["id"], kind, code, status, data)
                        st.success(t("td_added", c=code))
                        st.rerun()
            if devs:
                with st.expander(t("td_delete_title")):
                    did = st.selectbox(t("td_col_item"), [d["id"] for d in devs],
                                       format_func=lambda i: next(f"#{i} · {td.item_label(d['kind'], d['code'])}"
                                                                  for d in devs if d["id"] == i))
                    if st.button(t("td_delete"), type="secondary"):
                        db.delete_device(did)
                        st.rerun()
        else:
            st.caption(t("td_engineer_only"))

# ---------------------------------------------------------------- 2. Yoʻl boʻyicha
with tab_road:
    if road_id is None:
        st.info(t("td_need_road"))
    else:
        findings, all_devs = td.audit_road(road_id)
        n_sec = len(db.get_sections(road_id))
        insp = td.inspected_sections(road_id)
        sm = td.summary(findings)
        ui.cards([(t("td_card_items"), str(len(all_devs)), t("td_card_inspected", n=len(insp), total=n_sec)),
                  (sev_label("high"), str(sm["high"]), ""),
                  (sev_label("medium"), str(sm["medium"]), ""),
                  (sev_label("low"), str(sm["low"]), "")])
        if not all_devs:
            st.info(t("td_road_empty"))
        elif not findings:
            st.success(t("td_no_findings"))
        else:
            c1, c2 = st.columns(2)
            sev_f = c1.multiselect(t("td_col_severity"), list(td.SEVERITIES), default=list(td.SEVERITIES),
                                   format_func=sev_label)
            cat_f = c2.multiselect(t("td_col_category"), list(td.CATEGORIES), default=list(td.CATEGORIES),
                                   format_func=lambda c, lg=lang: t("td_cat_" + c, lang=lg))
            sel = [f for f in findings if f.severity in sev_f and f.category in cat_f]
            ui.df_table(findings_rows(sel))
            by_cat = pd.Series([t("td_cat_" + f.category) for f in findings]).value_counts()
            st.bar_chart(by_cat, horizontal=True, height=200)
        st.caption(t("td_road_note"))

# ---------------------------------------------------------------- 3. Katalog
with tab_cat:
    st.caption(t("td_cat_intro"))
    kind = st.radio(t("td_kind"), list(td.KINDS), horizontal=True,
                    format_func=lambda k, lg=lang: t("td_kind_" + k, lang=lg), key="td_cat_kind")
    q = st.text_input(t("td_search"), key="td_cat_q").strip().lower()
    its = td.items(kind)
    groups = td.groups()
    rows = []
    for x in its:
        name = L(x)
        if q and q not in x["code"].lower() and q not in name.lower():
            continue
        r = {t("td_col_code"): x["code"], t("td_col_name"): name}
        if kind == "sign":
            r[t("td_group")] = L(groups[x["group"]])
        else:
            r[t("td_col_colour")] = L(x, "colour")
        r[t("td_col_gost")] = x.get("gost_ref") or "—"
        r[t("td_col_norms")] = len(td.norms_for(kind, x["code"]))
        rows.append(r)
    st.caption(t("td_cat_count", n=len(rows)))
    ui.df_table(rows)
    if rows:
        code = st.selectbox(t("td_cat_pick"), [r[t("td_col_code")] for r in rows],
                            format_func=lambda c, k=kind: td.item_label(k, c), key="td_cat_pick")
        norms_block(kind, code)

# ---------------------------------------------------------------- 4. Manbalar
with tab_src:
    st.markdown(t("td_src_intro"))
    for s in td.catalog()["sources"]:
        st.markdown(f"**{s['id']} · {L(s, 'title')}** — {t('td_src_status_' + s['status'])}  \n"
                    f"{L(s, 'note')}" + (f"  \n{s['url']}" if s.get("url") else ""))
    st.markdown(f"#### {t('td_unsourced_title')}")
    st.caption(t("td_unsourced_intro"))
    for u in td.catalog()["unsourced"]:
        st.markdown(f"- **{L(u, 'title')}** — {L(u, 'note')}")
    st.markdown(f"#### {t('td_priority_title')}")
    st.markdown(t("td_priority_text"))
