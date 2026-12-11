"""PDF hisobot (reportlab, uch tilda) va Excel eksport."""
from __future__ import annotations

import io
from xml.sax.saxutils import escape as esc
import platform
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,  # noqa: E402
                                Table, TableStyle)

from . import db  # noqa: E402
from .i18n import L, fmt_num, get_lang, set_lang, t  # noqa: E402
from .analysis import group_labels, group_short, road_recommendations, road_results, star_distribution, worst_sections  # noqa: E402
from .scoring import STAR_COLORS, placeholder_status  # noqa: E402
from .settings import FONT_DIR  # noqa: E402



def _register_fonts():
    reg = FONT_DIR / "DejaVuSans.ttf"
    bold = FONT_DIR / "DejaVuSans-Bold.ttf"
    if not reg.exists() and platform.system() == "Windows":
        reg = Path("C:/Windows/Fonts/arial.ttf")
        bold = Path("C:/Windows/Fonts/arialbd.ttf")
    if "UzSans" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("UzSans", str(reg)))
        pdfmetrics.registerFont(TTFont("UzSans-Bold", str(bold)))
        from reportlab.pdfbase.pdfmetrics import registerFontFamily
        registerFontFamily("UzSans", normal="UzSans", bold="UzSans-Bold", italic="UzSans", boldItalic="UzSans-Bold")


def _styles():
    ss = getSampleStyleSheet()
    base = ParagraphStyle("uz", parent=ss["Normal"], fontName="UzSans", fontSize=10, leading=14)
    return {
        "title": ParagraphStyle("t", parent=base, fontName="UzSans-Bold", fontSize=20, leading=26, alignment=TA_CENTER),
        "sub": ParagraphStyle("s", parent=base, fontSize=12, leading=16, alignment=TA_CENTER),
        "h1": ParagraphStyle("h1", parent=base, fontName="UzSans-Bold", fontSize=14, leading=18, spaceBefore=10,
                             spaceAfter=6),
        "h2": ParagraphStyle("h2", parent=base, fontName="UzSans-Bold", fontSize=11, leading=15, spaceBefore=6,
                             spaceAfter=4),
        "p": base,
        "small": ParagraphStyle("sm", parent=base, fontSize=8, leading=10),
        "warn": ParagraphStyle("w", parent=base, textColor=colors.HexColor("#b00020"), fontSize=9, leading=12),
    }


def _table(data, col_widths=None, header=True):
    tbl = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "UzSans"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbbbbb")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    if header:
        style += [("FONTNAME", (0, 0), (-1, 0), "UzSans-Bold"),
                  ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5"))]
    tbl.setStyle(TableStyle(style))
    return tbl


def _map_image(df, group, title):
    fig, ax = plt.subplots(figsize=(7.5, 3.6), dpi=150)
    col = f"{group}_stars"
    for _, r in df.iterrows():
        lats = [c[0] for c in r["geometry"]]
        lons = [c[1] for c in r["geometry"]]
        star = None if r[col] != r[col] or r[col] is None else int(r[col])
        ax.plot(lons, lats, color=STAR_COLORS[star], linewidth=4, solid_capstyle="butt")
    ax.set_aspect(1 / max(0.2, abs(__import__("math").cos(__import__("math").radians(df.iloc[0]["geometry"][0][0])))))
    ax.set_title(title, fontsize=9)
    ax.ticklabel_format(useOffset=False, style="plain")
    ax.tick_params(labelsize=6)
    ax.set_xlabel(t("rp_lon"), fontsize=7)
    ax.set_ylabel(t("rp_lat"), fontsize=7)
    handles = [plt.Line2D([0], [0], color=STAR_COLORS[s], lw=4) for s in (5, 4, 3, 2, 1, None)]
    labels = ["5", "4", "3", "2", "1", t("not_rated")]
    ax.legend(handles, labels, fontsize=6, loc="best", title="★", title_fontsize=7)
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=17 * cm, height=8.2 * cm)


def _fmt_som(v):
    return f"{fmt_num(v)} {t('som')}"


def _in_lang(fn):
    """Hisobotni tanlangan tilda tuzib, soʻng interfeys tilini qaytaradi."""
    def wrapper(*args, lang=None, **kw):
        prev = get_lang()
        if lang:
            set_lang(lang)
        try:
            return fn(*args, **kw)
        finally:
            set_lang(prev)
    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


@_in_lang
def build_pdf(road_id, prepared_by="", organisation=""):
    """PDF hisobotni bayt koʻrinishida qaytaradi (lang=uz / en / ru)."""
    _register_fonts()
    st = _styles()
    road = db.get_road(road_id)
    df = road_results(road_id)
    labels = group_labels()
    short = group_short()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                            title=f"Yoʻlnazar AI: {road['name']}")
    el = []
    ph = placeholder_status()

    # 1. Muqova
    el += [Spacer(1, 3 * cm), Paragraph("Yoʻlnazar AI", st["title"]), Spacer(1, 0.4 * cm),
           Paragraph(t("rp_subtitle"), st["sub"]), Spacer(1, 1.2 * cm),
           Paragraph(f"<b>{t('road')}:</b> {esc(road['name'])}", st["sub"]),
           Paragraph(f"<b>{t('rp_area')}:</b> {esc(road.get('city') or '—')}", st["sub"]),
           Paragraph(f"<b>{t('rp_date')}:</b> {date.today().strftime('%d.%m.%Y')}", st["sub"])]
    if prepared_by:
        el.append(Paragraph(f"<b>{t('prepared_by')}:</b> {esc(prepared_by)}", st["sub"]))
    if organisation:
        el.append(Paragraph(f"<b>{t('organisation')}:</b> {esc(organisation)}", st["sub"]))
    el += [Spacer(1, 1.5 * cm), Paragraph(t("rp_disclaimer"), st["p"])]
    if road.get("is_sample"):
        el += [Spacer(1, 0.3 * cm), Paragraph(t("rp_sample_warn"), st["warn"])]
    if ph["placeholder"]:
        el += [Spacer(1, 0.3 * cm), Paragraph(
            t("rp_placeholder_warn", n=ph["placeholder"], total=ph["total"]), st["warn"])]
    el.append(PageBreak())

    # 2. Umumiy maʼlumot
    length_km = df["length_m"].sum() / 1000
    el += [Paragraph(t("rp_s1"), st["h1"]),
           _table([[t("rp_indicator"), t("rp_value")],
                   [t("kpi_length"), f"{length_km:.2f} km"],
                   [t("kpi_sections"), str(len(df))],
                   [t("kpi_coded"), f"{int(df['coded'].sum())} / {len(df)}"],
                   [t("source"), road.get("source") or "—"]], [7 * cm, 9 * cm])]

    # 3. Xarita va taqsimot
    el.append(Paragraph(t("rp_s2"), st["h1"]))
    for g, label in labels.items():
        dist, unrated = star_distribution(df, g)
        block = [Paragraph(label, st["h2"])]
        if df[f"{g}_stars"].notna().any():
            block.append(_map_image(df, g, f"{road['name']} — {label}"))
        rows = [["★", "km", "%"]] + [[f"{int(r['stars'])}", f"{r['km']:.2f}", f"{r['pct']:.1f}"]
                                     for _, r in dist.iterrows()]
        rows.append([t("not_rated"), f"{unrated:.2f}", ""])
        tbl = _table(rows, [4 * cm, 3 * cm, 3 * cm])
        for i, star in enumerate((5, 4, 3, 2, 1), start=1):
            tbl.setStyle(TableStyle([("BACKGROUND", (0, i), (0, i), colors.HexColor(STAR_COLORS[star])),
                                   ("TEXTCOLOR", (0, i), (0, i), colors.white if star in (1, 2) else colors.black)]))
        block += [tbl, Spacer(1, 0.3 * cm)]
        el.append(KeepTogether(block))

    # 4. Eng xavfli boʻlaklar
    el += [PageBreak(), Paragraph(t("rp_s3"), st["h1"])]
    for g, label in labels.items():
        w = worst_sections(df, g, n=10)
        if w.empty:
            continue
        el.append(Paragraph(label, st["h2"]))
        rows = [[t("col_section"), t("col_range_m"), t("col_score"), "★"]]
        for _, r in w.iterrows():
            rows.append([str(r["seq"]), f"{r['start_m']:.0f}–{r['end_m']:.0f}", f"{r[f'{g}_score']:.1f}",
                         str(int(r[f"{g}_stars"]))])
        el.append(_table(rows, [2.5 * cm, 4 * cm, 3 * cm, 2.5 * cm]))

    # 5. Tavsiyalar
    el += [PageBreak(), Paragraph(t("rp_s4"), st["h1"]),
           Paragraph(t("rp_recs_intro"), st["p"]), Spacer(1, 0.2 * cm)]
    rows = [[t("col_section"), t("col_cm"), t("rp_star_change"), t("col_price")]]
    total_cost, any_missing = 0.0, False
    for item in road_recommendations(road_id, top_sections=10, per_section=3):
        s = item["section"]
        for rec in item["recs"]:
            changes = []
            for g, before in item["results"].items():
                after = rec["after"][g]
                if before.rated and after.rated and before.stars != after.stars:
                    changes.append(f"{short[g]}: {before.stars}→{after.stars}")
            cost = rec["cm"].get("cost_som")
            if cost is None:
                any_missing = True
            else:
                qty = ((s["end_m"] - s["start_m"]) / 100) if rec["cm"].get("per_100m") else 1
                total_cost += cost * qty
            rows.append([str(s["seq"]), Paragraph(esc(L(rec["cm"])), st["small"]),
                         Paragraph(", ".join(changes) or t("score_drops_only"), st["small"]),
                         _fmt_som(cost) if cost is not None else "—"])
    if len(rows) > 1:
        el.append(_table(rows, [2 * cm, 6.8 * cm, 5 * cm, 3 * cm]))
        el.append(Spacer(1, 0.2 * cm))
        el.append(Paragraph(f"{t('cost_known')}: {_fmt_som(total_cost)}"
                            + (f" ({t('rp_some_missing')})" if any_missing else ""), st["p"]))
    else:
        el.append(Paragraph(t("no_recs"), st["p"]))

    # Yoʻl belgilari va chiziqlar
    el += _devices_section(road_id, st)

    # 6. Metodika
    el += [PageBreak(), Paragraph(t("rp_s5"), st["h1"]),
           Paragraph(t("rp_method"), st["p"]), Spacer(1, 0.2 * cm),
           Paragraph(f"{t('rp_bands_source')}: {esc(ph['bands_source'] or '—')}", st["p"]), Spacer(1, 0.2 * cm),
           Paragraph(t("rp_disclaimer"), st["p"])]
    if ph["placeholder"]:
        el.append(Paragraph(t("rp_placeholder_method", n=ph["placeholder"]), st["warn"]))

    def _footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("UzSans", 7.5)
        canvas.drawString(1.8 * cm, 1 * cm, t("rp_footer"))
        canvas.drawRightString(A4[0] - 1.8 * cm, 1 * cm, t("rp_page", n=doc_.page))
        canvas.restoreState()

    doc.build(el, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


def _devices_section(road_id, st):
    from . import traffic_devices as td
    findings, devs = td.audit_road(road_id)
    el = [PageBreak(), Paragraph(t("td_rp_title"), st["h1"])]
    if not devs:
        return el + [Paragraph(t("td_rp_none"), st["p"])]
    sm = td.summary(findings)
    el.append(Paragraph(t("td_rp_summary", n=len(devs), i=len(td.inspected_sections(road_id)),
                          total=len(db.get_sections(road_id)), h=sm["high"], m=sm["medium"], l=sm["low"]), st["p"]))
    if findings:
        el += [Spacer(1, 0.2 * cm), Paragraph(t("td_rp_top"), st["p"]), Spacer(1, 0.15 * cm)]
        rows = [[Paragraph(esc(t(k)), st["small"]) for k in
                 ("td_col_section", "td_col_item", "td_col_severity", "td_col_issue", "td_col_norm")]]
        for f in findings[:25]:
            rows.append([str(f.seq or ""), Paragraph(esc(td.item_label(f.kind, f.code) if f.code else "—"), st["small"]),
                         t("td_sev_" + f.severity), Paragraph(esc(f.message()), st["small"]),
                         Paragraph(esc(f.ref() or "—"), st["small"])])
        el.append(_table(rows, [1.8 * cm, 3.8 * cm, 2.1 * cm, 5.4 * cm, 3.7 * cm]))
    return el


def _devices_frames(road_id):
    import pandas as pd
    from . import traffic_devices as td
    findings, devs = td.audit_road(road_id)
    inv = []
    for d in devs:
        row = {t("td_col_section"): d["seq"], t("td_col_kind"): t("td_kind_" + d["kind"]),
               t("td_col_code"): d["code"], t("td_col_name"): td.item_label(d["kind"], d["code"]).split(" — ", 1)[-1],
               t("td_col_status"): td.opt_label("status", d["status"])}
        for k, v in (d.get("data") or {}).items():
            row[t("td_fld_" + k) if t("td_fld_" + k) != "td_fld_" + k else k] = (
                td.opt_label(k, v) if k in td.OPTIONS and v else v)
        inv.append(row)
    fr = [{t("td_col_section"): f.seq, t("td_col_item"): td.item_label(f.kind, f.code) if f.code else "—",
           t("td_col_severity"): t("td_sev_" + f.severity), t("td_col_category"): t("td_cat_" + f.category),
           t("td_col_issue"): f.message(), t("td_col_norm"): f.ref()} for f in findings]
    return pd.DataFrame(inv), pd.DataFrame(fr)


@_in_lang
def build_excel(road_id):
    from .analysis import option_label
    from . import configs
    df = road_results(road_id)
    secs = {s["id"]: s for s in db.get_sections(road_id)}
    rows = []
    labels = group_labels()
    for _, r in df.iterrows():
        s = secs[r["section_id"]]
        row = {t("col_section"): r["seq"], t("col_start_m"): round(r["start_m"]), t("col_end_m"): round(r["end_m"]),
               t("status_coded"): "✓" if r["coded"] else ""}
        for g, label in labels.items():
            sc = r[f"{g}_score"]
            row[f"{label}: {t('col_score')}"] = None if sc != sc else round(sc, 2)
            row[f"{label}: ★"] = r[f"{g}_stars"]
        for a in configs.attributes()["attributes"]:
            v = s["attributes"].get(a["key"])
            row[L(a)] = option_label(a["key"], v) if v is not None else None
        rows.append(row)
    import pandas as pd
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame(rows).to_excel(xw, index=False, sheet_name="Yolnazar")
        inv, fr = _devices_frames(road_id)
        if not inv.empty:
            inv.to_excel(xw, index=False, sheet_name=t("td_inv_title")[:31])
            fr.to_excel(xw, index=False, sheet_name=t("td_findings_title")[:31])
    return buf.getvalue()
