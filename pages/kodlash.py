import streamlit as st

from yolnazar import configs, db, ui
from yolnazar.ai import is_available
from yolnazar.i18n import L, get_lang, t
from yolnazar.scoring import score_section

road_id = ui.setup("nav_coding", "coding_subtitle")
if road_id is None:
    st.stop()
if not ui.is_engineer():
    st.info(t("engineer_only_coding"))
    st.stop()

sections = db.get_sections(road_id)
seqs = [s["seq"] for s in sections]
by_seq = {s["seq"]: s for s in sections}
cur = st.session_state.get("section_seq", seqs[0])
if cur not in by_seq:
    cur = seqs[0]
st.session_state["section_seq"] = cur

attrs_cfg = configs.attributes()
attr_list = attrs_cfg["attributes"]
defaults = configs.defaults()


def _key(sid, k):
    return f"a_{sid}_{k}"


def _load_into_state(sid, values):
    for a in attr_list:
        v = values.get(a["key"], defaults[a["key"]])
        st.session_state[_key(sid, a["key"])] = int(v) if a["type"] == "number" else str(v)


def _copy_prev(sid, seq):
    prev = by_seq.get(seq - 1)
    if prev:
        _load_into_state(sid, prev["attributes"])


def _go(seq):
    st.session_state["section_seq"] = seq
    st.session_state["sel_seq"] = seq


def _on_select():
    st.session_state["section_seq"] = st.session_state["sel_seq"]


st.session_state.setdefault("sel_seq", cur)
if st.session_state["sel_seq"] != cur:
    st.session_state["sel_seq"] = cur
c1, c2, c3 = st.columns([3, 1, 1], vertical_alignment="bottom")
c1.selectbox(t("section"), seqs, key="sel_seq", on_change=_on_select,
             format_func=lambda q, lg=get_lang(): t("section_label", lang=lg, n=q, a=f"{by_seq[q]['start_m']:.0f}",
                                     b=f"{by_seq[q]['end_m']:.0f}") + ("  ✓" if by_seq[q]["coded"] else ""))
seq = st.session_state["section_seq"]
if st.session_state.get("flash_saved"):
    st.toast(t("saved_n", n=st.session_state.pop("flash_saved")), icon="✅")
sec = by_seq[seq]
sid = sec["id"]
c2.button("◀", on_click=_go, args=(max(seqs[0], seq - 1),), width="stretch", help=t("prev"))
c3.button("▶", on_click=_go, args=(min(seqs[-1], seq + 1),), width="stretch", help=t("next"))

if _key(sid, attr_list[0]["key"]) not in st.session_state:
    _load_into_state(sid, sec["attributes"])

b1, b2 = st.columns(2)
b1.button(t("copy_prev"), on_click=_copy_prev, args=(sid, seq), disabled=seq == seqs[0], width="stretch")
b2.button(t("ai_fill"), disabled=not is_available(), help=t("ai_fill_help"), width="stretch")

status = t("status_coded") if sec["coded"] else t("status_not_coded")
st.caption(f"{t('status')}: {status} · AI: {t('ai_none') if (sec.get('ai_status') in (None, 'yoq')) else sec['ai_status']}")

with st.form(f"form_{sid}", border=True):
    tabs = st.tabs([L(g) for g in attrs_cfg["groups"]])
    for tab, grp in zip(tabs, attrs_cfg["groups"]):
        with tab:
            cols = st.columns(2)
            items = [a for a in attr_list if a["group"] == grp["key"]]
            for i, a in enumerate(items):
                with cols[i % 2]:
                    k = _key(sid, a["key"])
                    if a["type"] == "number":
                        st.number_input(L(a), min_value=a.get("min", 0), max_value=a.get("max", 200),
                                        step=a.get("step", 1), key=k, help=L(a, "help") or None)
                    else:
                        codes = [o["code"] for o in a["options"]]
                        labels = {o["code"]: L(o) for o in a["options"]}
                        st.selectbox(L(a), codes, format_func=lambda c, lb=labels: lb[c], key=k,
                                     help=f"iRAP: {a['irap_name']}")
    notes = st.text_area(t("notes"), value=sec.get("notes") or "", height=70)
    bulk_to = st.number_input(t("bulk_to"), min_value=0, max_value=seqs[-1], value=0, step=1, help=t("bulk_help"))
    f1, f2 = st.columns(2)
    save = f1.form_submit_button(t("save"), type="primary", width="stretch")
    save_next = f2.form_submit_button(t("save_next"), width="stretch")

if save or save_next:
    values = {}
    for a in attr_list:
        v = st.session_state[_key(sid, a["key"])]
        values[a["key"]] = int(v) if a["type"] == "number" else v
    db.save_section_attributes(sid, values, coded=True, coded_by=ui.ROLE_ENGINEER, notes=notes)
    n = 1
    if bulk_to and bulk_to > seq:
        for q in range(seq + 1, int(bulk_to) + 1):
            if q in by_seq:
                db.save_section_attributes(by_seq[q]["id"], values, coded=True, coded_by=ui.ROLE_ENGINEER)
                st.session_state.pop(_key(by_seq[q]["id"], attr_list[0]["key"]), None)
                n += 1
    st.session_state["flash_saved"] = n
    if save_next and seq < seqs[-1]:
        st.session_state["section_seq"] = seq + 1  # tanlash maydoni keyingi ishga tushishda moslanadi
    st.rerun()

st.markdown(f"#### {t('live_score')}")
values = {a["key"]: st.session_state.get(_key(sid, a["key"])) for a in attr_list}
res = score_section(values)
cols = st.columns(len(res))
for col, (g, r) in zip(cols, res.items()):
    if r.rated:
        col.markdown(ui.card(r.label, ui.chip(r.stars), f"{t('score_short')} {r.score:.1f}"), unsafe_allow_html=True)
    else:
        col.markdown(ui.card(r.label, "—", t("not_rated_short")), unsafe_allow_html=True)
st.caption(t("live_score_note"))
