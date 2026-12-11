import pandas as pd
import streamlit as st

from yolnazar import configs, ui
from yolnazar.i18n import L, t
from yolnazar.scoring import placeholder_status
from yolnazar.settings import CONFIG_DIR, DB_PATH

ui.setup("nav_settings", "settings_subtitle")

ph = placeholder_status()
st.markdown(f"#### {t('coef_status')}")
if ph["placeholder"]:
    st.error(t("coef_placeholder_n", n=ph["placeholder"], total=ph["total"]))
else:
    st.success(t("coef_all_irap"))
st.markdown(f"**{t('star_bands')}:** {'iRAP' if ph['bands_status'] == 'irap' else t('coef_placeholder')} · "
            f"{t('source')}: {ph['bands_source']}")
bands = configs.bands()["band_sets"]
ui.df_table([{t("col_group"): L(v), "5★ <": v["upper"]["5"], "4★ <": v["upper"]["4"], "3★ <": v["upper"]["3"],
              "2★ <": v["upper"]["2"], "1★ ≥": v["upper"]["2"]} for v in bands.values()])
with st.expander(t("placeholder_list")):
    ui.df_table([{t("col_group"): a, t("col_crash_type"): b} for a, b in ph["items"]])
st.caption(t("coef_file_hint", path=str(CONFIG_DIR / "irap_factors.json")))
if st.button(t("reload_configs")):
    configs.reload_all()
    st.rerun()

st.markdown(f"#### {t('cm_prices')}")
if not ui.is_engineer():
    st.info(t("engineer_only_prices"))
cms = configs.countermeasures()["countermeasures"]
df = pd.DataFrame([{"id": c["id"], t("col_cm"): L(c), t("col_unit"): L(c["unit"]), t("col_price"): c.get("cost_som")}
                   for c in cms])
edited = st.data_editor(df, hide_index=True, width="stretch",
                        disabled=["id", t("col_cm"), t("col_unit")] if ui.is_engineer() else True,
                        column_config={"id": None})
if ui.is_engineer() and st.button(t("save_prices"), type="primary"):
    prices = {r["id"]: (None if pd.isna(r[t("col_price")]) else float(r[t("col_price")]))
              for _, r in edited.iterrows()}
    configs.save_prices(prices)
    st.success(t("saved"))

st.markdown(f"#### {t('files')}")
st.code(f"DB: {DB_PATH}\nConfig: {CONFIG_DIR}")
