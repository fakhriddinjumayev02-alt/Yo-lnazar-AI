"""Yoʻlnazar AI — ishga tushirish nuqtasi.

Ishga tushirish:  streamlit run app.py   (yoki: python run.py)
"""
import streamlit as st

from yolnazar.i18n import set_lang, t

st.set_page_config(page_title="Yoʻlnazar AI", page_icon="🛣️", layout="wide", initial_sidebar_state="auto")
set_lang(st.session_state.get("lang", "uz"))

pages = [
    st.Page("pages/bosh_sahifa.py", title=t("nav_home"), icon="🏠", default=True),
    st.Page("pages/xarita.py", title=t("nav_map"), icon="🗺️"),
    st.Page("pages/tahlil.py", title=t("nav_analysis"), icon="🔍"),
    st.Page("pages/kodlash.py", title=t("nav_coding"), icon="✏️"),
    st.Page("pages/belgilar.py", title=t("nav_signs"), icon="🚸"),
    st.Page("pages/yol_qoshish.py", title=t("nav_add_road"), icon="➕"),
    st.Page("pages/dala_import.py", title=t("nav_field_import"), icon="📱"),
    st.Page("pages/hisobot.py", title=t("nav_report"), icon="📄"),
    st.Page("pages/sozlamalar.py", title=t("nav_settings"), icon="⚙️"),
]
st.navigation(pages).run()
