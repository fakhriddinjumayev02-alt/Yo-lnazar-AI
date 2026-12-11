import re

import streamlit as st

from yolnazar import db, report, ui
from yolnazar.i18n import LANGUAGES, get_lang, t

road_id = ui.setup("nav_report", "report_subtitle")
ui.placeholder_banner()
if road_id is None:
    st.stop()

road = db.get_road(road_id)
with st.container(border=True):
    st.markdown(f"**{t('road')}:** {road['name']}")
    c1, c2, c3 = st.columns([2, 2, 1])
    prepared_by = c1.text_input(t("prepared_by"), key="prepared_by")
    org = c2.text_input(t("organisation"), key="org")
    langs = list(LANGUAGES)
    rep_lang = c3.selectbox(t("report_lang"), langs, index=langs.index(get_lang()),
                            format_func=lambda k: LANGUAGES[k])
    safe = re.sub(r"[^\w\-]+", "_", road["name"])[:40]
    if st.button(t("make_pdf"), type="primary", width="stretch"):
        with st.spinner(t("preparing")):
            st.session_state["pdf_bytes"] = report.build_pdf(road_id, prepared_by, org, lang=rep_lang)
            st.session_state["pdf_key"] = (road_id, rep_lang)
    if st.session_state.get("pdf_key") == (road_id, rep_lang) and st.session_state.get("pdf_bytes"):
        st.download_button(t("download_pdf"), st.session_state["pdf_bytes"],
                           file_name=f"Yolnazar_{safe}_{rep_lang}.pdf", mime="application/pdf",
                           width="stretch")
    st.caption(t("pdf_contents"))

with st.container(border=True):
    st.markdown(f"**{t('excel_export')}**  \n{t('excel_desc')}")
    st.download_button(t("download_excel"), report.build_excel(road_id, lang=get_lang()), file_name=f"Yolnazar_{safe}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       width="stretch")
