import streamlit as st

from yolnazar import configs, db, ui
from yolnazar.analysis import group_labels, road_results, star_distribution, treatment_cost
from yolnazar.countermeasures import applicable, apply_many, catalog, recommend
from yolnazar.i18n import L, fmt_num, get_lang, t
from yolnazar.scoring import score_section, top_risks

road_id = ui.setup("nav_analysis", "analysis_subtitle")
ui.placeholder_banner()
if road_id is None:
    st.stop()

sections = db.get_sections(road_id)
seqs = [s["seq"] for s in sections]
by_seq = {s["seq"]: s for s in sections}
cur = st.session_state.get("section_seq", seqs[0])
seq = st.selectbox(t("section"), seqs, index=seqs.index(cur) if cur in seqs else 0,
                   format_func=lambda q, lg=get_lang(): t("section_label", lang=lg, n=q, a=f"{by_seq[q]['start_m']:.0f}",
                                           b=f"{by_seq[q]['end_m']:.0f}"))
st.session_state["section_seq"] = seq
sec = by_seq[seq]
labels = group_labels()

if not sec["coded"]:
    st.warning(t("section_not_coded"))
    st.page_link("pages/kodlash.py", label=t("go_coding", n=seq), icon="✏️")
    st.stop()

attrs = sec["attributes"]
res = score_section(attrs)

st.markdown(f"#### {t('current_rating')}")
cols = st.columns(len(res))
for col, (g, r) in zip(cols, res.items()):
    if not r.rated:
        col.markdown(ui.card(r.label, "—", t("not_rated_short")), unsafe_allow_html=True)
        continue
    sub = f"{t('score_short')} {r.score:.1f}"
    for subk, (sc, stv) in r.sub_scores.items():
        sub += f"<br>{t('sub_' + subk)}: {stv} ★"
    col.markdown(ui.card(r.label, ui.chip(r.stars), sub), unsafe_allow_html=True)

st.markdown(f"#### {t('main_risks')}")
for g, r in res.items():
    risks = top_risks(r)
    if not risks:
        continue
    with st.expander(f"{r.label} · {r.stars} ★", expanded=r.stars is not None and r.stars <= 2):
        for ct, worst in risks:
            share = ct.score / r.score * 100 if r.score else 0
            reasons = "; ".join(f"{configs.attr_label(a)}: {configs.option_label(a, c)} (×{f:.2f})"
                                for _fg, a, c, f in worst)
            st.markdown(f"- **{ct.label}** — {t('share_of_score', p=f'{share:.0f}')}"
                        + (f". {t('because')}: {reasons}" if reasons else ""))
        ui.df_table([{t("col_crash_type"): ct.label, t("col_score"): round(ct.score, 2),
                      t("col_speed_factor"): round(ct.speed_factor, 2),
                      t("col_coef"): t("coef_placeholder") if ct.placeholder else "iRAP"} for ct in r.crash_types])
        if st.toggle(t("show_factors"), key=f"det_{g}"):
            ui.df_table([{t("col_crash_type"): ct.label, t("col_factor_type"): t("fg_" + fg),
                          t("col_attribute"): configs.attr_label(a), t("col_value"): configs.option_label(a, c),
                          t("col_factor"): f} for ct in r.crash_types for fg, a, c, f in ct.factors])

st.markdown(f"#### {t('recommended')}")
recs = recommend(attrs, top=6)
if not recs:
    st.caption(t("no_recs"))
for rec in recs:
    changes = [f"{labels[g]} {res[g].stars}→{rec['after'][g].stars}" for g in res
               if res[g].rated and rec["after"][g].rated and res[g].stars != rec["after"][g].stars]
    cost = rec["cm"].get("cost_som")
    price = (f"{fmt_num(cost)} {t('som')} / {L(rec['cm']['unit'])}" if cost else t("no_price"))
    chips = "".join(ui.chip(rec["after"][g].stars, c) for g, c in
                    zip([g for g in res if res[g].rated and rec["after"][g].rated
                         and res[g].stars != rec["after"][g].stars], changes))
    st.markdown(f"<div class='yn-card' style='margin-bottom:8px'><b>{L(rec['cm'])}</b><br>"
                f"{chips or t('score_drops_only')}<div class='sub'>{price}</div></div>", unsafe_allow_html=True)

st.markdown(f"#### {t('what_if')}")
options = [cm for cm in catalog() if applicable(cm, attrs)]
opt_ids = [cm["id"] for cm in options]
names = {cm["id"]: L(cm) for cm in catalog()}
default = [c for c in sec["treatments"] if c in opt_ids]
chosen = st.multiselect(t("choose_cms"), opt_ids, default=default, format_func=lambda c: names[c])
after = score_section(apply_many(chosen, attrs))
rows = []
for g, r in res.items():
    a = after[g]
    rows.append({t("col_group"): labels[g],
                 t("col_now"): f"{r.stars} ★ ({r.score:.1f})" if r.rated else "—",
                 t("col_after"): f"{a.stars} ★ ({a.score:.1f})" if a.rated else "—",
                 t("col_reduction"): f"{(1 - a.score / r.score) * 100:.0f}%" if r.rated and r.score else "—"})
ui.df_table(rows)
total, missing = treatment_cost(chosen, sec["end_m"] - sec["start_m"])
if chosen:
    st.markdown(f"{t('cost_known')}: **{fmt_num(total)} {t('som')}**"
                + (f" · {t('no_price_for')}: {', '.join(missing)}" if missing else ""))
if ui.is_engineer() and st.button(t("save_plan"), type="primary"):
    db.save_treatments(sec["id"], chosen)
    st.success(t("plan_saved"))

st.divider()
st.markdown(f"#### {t('whole_road_compare')}")
group = ui.group_select(key="cmp_group")
d1, _ = star_distribution(road_results(road_id), group)
d2, _ = star_distribution(road_results(road_id, with_treatments=True), group)
ui.df_table([{t("col_stars"): f"{int(a)} ★", t("col_now_km"): b, t("col_after_km"): c}
             for a, b, c in zip(d1["stars"], d1["km"], d2["km"])])
