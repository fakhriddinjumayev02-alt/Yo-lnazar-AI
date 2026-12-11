"""Yoʻl belgilari va yotiq chiziqlar: katalog, meʼyorlar va tekshiruv.

Tekshiruv haydovchi nuqtai nazaridan olib boriladi:
  * notoʻgʻri oʻrnatish (balandlik, chetdan masofa, xavfli joygacha masofa, toʻxtash chizigʻi joyi);
  * koʻrinish (koʻrinish masofasi, toʻsilganligi, tunda koʻrinishi);
  * holat (iflos, rangi oʻchgan, shikastlangan, nur qaytarishi past, chiziq yeyilgan);
  * yetishmaydigan belgi va chiziqlar (boʻlak atributlariga koʻra);
  * bir-biriga yoki joyga mos kelmaydigan belgilar.
Har bir topilma meʼyor (manba + band) bilan qaytariladi. Qiymatlar faqat config/traffic_devices.json dan olinadi.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import configs
from .i18n import L, t

KINDS = ("sign", "marking")
SEVERITIES = ("high", "medium", "low")
SEV_ICON = {"high": "🔴", "medium": "🟠", "low": "🟡"}
CATEGORIES = ("placement", "visibility", "condition", "missing", "conflict")

# Kiritish shakli uchun tanlovlar (ichki kodlar; ekranda t("td_opt_<maydon>_<kod>") bilan)
OPTIONS = {
    "status": ["present", "missing"],
    "side": ["right", "left", "over", "island"],
    "mount": ["side", "overhead", "shoulder", "island", "portable"],
    "obstruction": ["none", "partial", "full"],
    "obstruction_cause": ["vegetation", "sign", "advert", "vehicle", "structure", "other"],
    "condition": ["good", "dirty", "faded", "damaged", "bent"],
    "retro_colour": ["white", "yellow", "red", "green", "blue"],
    "material": ["paint", "thermoplastic", "cold_plastic", "tape"],
    "night_visible": ["unknown", "yes", "no"],
    "ref_type": ["none", "signal_overhead", "signal_side", "rail_barrier", "rail", "ped_crossing"],
}
DURABLE = {"thermoplastic", "cold_plastic", "tape"}
PRIORITY_CODES = ("2.1", "2.2", "2.3.1", "2.3.2", "2.3.3", "2.4", "2.5", "2.6", "2.7")
CHEVRONS = ("1.31.1", "1.31.2", "1.31.3")
CROSSING_SIGNS = ("5.16.1", "5.16.2")
CROSSING_MARKS = ("1.14.1", "1.14.2", "1.14.4")


def opt_label(field_name, code, lang=None):
    """Tanlov qiymatining nomi joriy tilda (locales: td_opt_<maydon>_<kod>)."""
    return t("td_opt_%s_%s" % (field_name, code), lang=lang)


# ---------------------------------------------------------------- katalog

def catalog():
    return configs.traffic_devices()


def groups():
    return {g["key"]: g for g in catalog()["groups"]}


def items(kind):
    return catalog()["signs" if kind == "sign" else "markings"]


def item(kind, code):
    for it in items(kind):
        if it["code"] == code:
            return it
    return None


def item_label(kind, code):
    it = item(kind, code)
    return f"{code} — {L(it)}" if it else code


def sources():
    return {s["id"]: s for s in catalog()["sources"]}


def norms():
    return {n["id"]: n for n in catalog()["norms"]}


def _code_match(code, pattern):
    return code == pattern or code.startswith(pattern + ".")


def _in_scope(scope, kind, code):
    if scope.get("kind") not in (kind, "any"):
        return False
    if code in scope.get("exclude", []):
        return False
    if scope.get("all"):
        return True
    if any(_code_match(code, c) for c in scope.get("codes", [])):
        return True
    return code.split(".")[0] in scope.get("groups", []) if kind == "sign" else False


def norms_for(kind, code):
    """Belgi yoki chiziqqa taalluqli meʼyorlar: avval oʻziga xoslari, keyin umumiylari."""
    own, general = [], []
    for n in catalog()["norms"]:
        if _in_scope(n["scope"], kind, code):
            (general if n["scope"].get("all") else own).append(n)
    return own + general


def norm_ref(n):
    """Meʼyor manbasi qisqa koʻrinishda: «GOST 23457-86, 2.1.11; GOST R 52289-2004, 5.1.8»."""
    src = sources()
    parts = [(n["source"], n.get("clause", ""))] + [(a["source"], a["clause"]) for a in n.get("also", [])]
    return "; ".join(f"{src[s]['short']}" + (f", {c}" if c else "") for s, c in parts)


def val(norm_id, key, default=None):
    return norms()[norm_id]["values"].get(key, default)


# ---------------------------------------------------------------- topilma

@dataclass
class Finding:
    severity: str
    category: str
    key: str
    norm_id: str | None
    kind: str | None = None
    code: str | None = None
    seq: int | None = None
    device_id: int | None = None
    args: dict = field(default_factory=dict)

    def message(self, lang=None):
        args = dict(self.args)
        for k, v in list(args.items()):
            if isinstance(v, float):
                args[k] = f"{v:g}"
        return t(self.key, lang=lang, **args)

    def ref(self):
        return norm_ref(norms()[self.norm_id]) if self.norm_id else ""


def _rng(x):
    return f"{x[0]:g}–{x[1]:g}"


def _num(v):
    try:
        return None if v is None or v == "" else float(v)
    except (TypeError, ValueError):
        return None


def _area(attrs):
    return "rural" if attrs.get("area_type") == "rural" else "urban"


def stopping_distance(speed):
    """SHNQ 2.07.06-24, 13-ilova: tezlikka mos (yuqoriga yaxlitlab) toʻxtash uchun eng kam koʻrish masofasi."""
    table = {int(k): v for k, v in val("sight_dist", "stopping", {}).items()}
    sp = _num(speed)
    if not table or sp is None:
        return None
    for k in sorted(table):
        if sp <= k:
            return table[k]
    return table[max(table)]


# ---------------------------------------------------------------- bitta belgi/chiziq

def check_device(dev, attrs):
    """Bitta yozuv uchun topilmalar roʻyxati."""
    kind, code, d = dev["kind"], dev["code"], dev.get("data") or {}
    base = dict(kind=kind, code=code, seq=dev.get("seq"), device_id=dev.get("id"))
    out = []

    def add(sev, cat, key, norm_id, **args):
        out.append(Finding(sev, cat, key, norm_id, args=args, **base))

    if dev.get("status") == "missing":
        add("high", "missing", "td_f_recorded_missing", None)
        return out
    area = _area(attrs)
    if kind == "sign":
        _check_sign_place(code, d, area, add)
    else:
        _check_marking(code, d, attrs, add)
    _check_visibility(kind, code, d, attrs, add)
    _check_condition(kind, code, d, add)
    return out


def _check_sign_place(code, d, area, add):
    h, off, dist = _num(d.get("height_m")), _num(d.get("offset_m")), _num(d.get("dist_hazard_m"))
    mount = d.get("mount", "side")
    # Balandlik
    if h is not None:
        if code in CHEVRONS:
            r = val("w_chevron", "height_m")
            if not r[0] <= h <= r[1]:
                add("medium", "placement", "td_f_height", "w_chevron", v=h, r=_rng(r))
        elif mount == "side":
            if area == "urban":
                r = val("sg_height_86", "urban_side_m")
                if not r[0] <= h <= r[1]:
                    add("medium", "placement", "td_f_height", "sg_height_86", v=h, r=_rng(r))
            else:
                r, alt = val("sg_height_86", "rural_side_m"), val("sg_height", "rural_side_m")
                if alt[0] <= h <= alt[1] and h > r[1]:
                    add("low", "placement", "td_f_height_alt", "sg_height_86", v=h, r=_rng(r), alt=_rng(alt))
                elif not r[0] <= h <= r[1]:
                    add("medium", "placement", "td_f_height", "sg_height_86", v=h, r=_rng(r))
        elif mount == "overhead":
            r = val("sg_height_86", "overhead_m")
            if not r[0] <= h <= r[1]:
                add("high" if h < r[0] else "medium", "placement", "td_f_height", "sg_height_86", v=h, r=_rng(r))
        elif mount in ("island", "portable"):
            mn, r = val("sg_height_86", "island_min_m"), val("sg_height", "island_m")
            if h < mn:
                add("medium", "placement", "td_f_height_min", "sg_height_86", v=h, m=mn)
            elif h > r[1]:
                add("low", "placement", "td_f_height_alt", "sg_height", v=h, r=_rng(r), alt=f"≥{mn:g}")
        elif mount == "shoulder":
            mn = val("sg_offset_86", "shoulder_height_min_m")
            if h < mn:
                add("medium", "placement", "td_f_height_min", "sg_offset_86", v=h, m=mn)
    # Chetdan masofa
    if off is not None:
        if mount == "shoulder":
            mn = val("sg_offset_86", "shoulder_min_m")
            if off < mn:
                add("medium", "placement", "td_f_offset_min", "sg_offset_86", v=off, m=mn)
        elif mount == "side":
            info = code in val("sg_offset_86", "info_codes", [])
            r = val("sg_offset_86", "info_m" if info else "side_m")
            if not r[0] <= off <= r[1]:
                add("medium", "placement", "td_f_offset", "sg_offset_86", v=off, r=_rng(r))
    # Xavfli joy yoki obyektgacha masofa
    if dist is None:
        return
    plate = bool(d.get("plate_711"))
    if code in ("1.3.1", "1.3.2"):
        mn = val("w_rail", "min_m")
        if dist < mn:
            add("medium", "placement", "td_f_rail", "w_rail", v=dist, m=mn)
        return
    if code in CROSSING_SIGNS:
        mx = val("i_cross", "max_m")
        if dist > mx:
            add("medium", "placement", "td_f_cross_edge", "i_cross", v=dist, m=mx)
        return
    if plate:
        return
    nid = None
    if _in_scope(norms()["w_advance"]["scope"], "sign", code):
        nid = "w_advance"
    elif code in ("2.3.1", "2.3.2", "2.3.3"):
        nid = "p_minor"
    elif code in ("5.20.1", "5.20.2"):
        nid = "i_direction"
    if not nid:
        return
    r = val(nid, f"{area}_m")
    if code == "1.23":
        s = val("w_works", "short_m")
        if s[0] <= dist <= s[1]:
            return
    lo = 0 if code in ("1.13", "1.14") else r[0]
    if dist < lo:
        add("high", "placement", "td_f_adv_short", nid, v=dist, r=_rng(r))
    elif dist > r[1]:
        add("medium", "placement", "td_f_adv_long", nid, v=dist, r=_rng(r))


def _check_marking(code, d, attrs, add):
    speed = _num(attrs.get("speed_limit")) or 60
    band = "le60" if speed <= 60 else "gt60"
    tol = val("mk_tol", "dash_m", 0.05)
    dash, gap = _num(d.get("dash_m")), _num(d.get("gap_m"))
    nid = "mk_1_5" if code == "1.5" else ("mk_1_6" if code in ("1.6", "1.9", "1.11") else None)
    if nid and (dash is not None or gap is not None):
        rr = val(nid, band)
        short_ok = code == "1.11" and dash is not None and abs(dash - 0.9) <= tol and (gap is None or abs(gap - 0.3) <= tol)
        if not short_ok:
            if dash is not None and not rr["dash"][0] - tol <= dash <= rr["dash"][1] + tol:
                add("low", "placement", "td_f_dash", nid, v=dash, r=_rng(rr["dash"]), s=int(speed))
            if gap is not None and not rr["gap"][0] - tol <= gap <= rr["gap"][1] + tol:
                add("low", "placement", "td_f_gap", nid, v=gap, r=_rng(rr["gap"]), s=int(speed))
    w = _num(d.get("width_m"))
    if code == "1.8" and w is not None:
        opts = val("mk_1_8", "width_m")
        wt = val("mk_tol", "width_m", 0.01)
        if all(abs(w - x) > wt for x in opts.values()):
            add("low", "placement", "td_f_width_18", "mk_1_8", v=w)
    cw = _num(d.get("crossing_width_m"))
    if code in CROSSING_MARKS and cw is not None:
        mn = val("mk_zebra", "min_width_m")
        if cw < mn:
            add("medium", "placement", "td_f_cross_width", "mk_zebra", v=cw, m=mn)
    ln = _num(d.get("length_m"))
    if code == "1.6" and ln is not None:
        mn = val("mk_1_6_len", "min_len_m")[0 if band == "le60" else 1]
        if ln < mn:
            add("medium", "placement", "td_f_len16", "mk_1_6_len", v=ln, m=mn)
    rt, rd = d.get("ref_type", "none"), _num(d.get("ref_dist_m"))
    if code == "1.12" and rt != "none" and rd is not None:
        mn = val("mk_stop_86", rt)
        if mn is not None and rd < mn:
            add("high", "placement", "td_f_stop_short", "mk_stop_86", v=rd, m=mn, ref=opt_label("ref_type", rt))
        upper = {"signal_overhead": val("mk_stop", "overhead_m"), "signal_side": val("mk_stop", "side_m")}.get(rt)
        if upper and rd > upper[1]:
            add("low", "placement", "td_f_stop_long", "mk_stop", v=rd, r=_rng(upper), ref=opt_label("ref_type", rt))
    # Yeyilish, nur qaytarish, tunda koʻrinish
    wear = _num(d.get("wear_pct"))
    if wear is not None:
        lim = val("mk_service", "wear_durable_pct" if d.get("material") in DURABLE else "wear_paint_pct")
        if wear > lim:
            sev = "high" if code in CROSSING_MARKS + ("1.12", "1.1") else "medium"
            add(sev, "condition", "td_f_wear", "mk_service", v=wear, m=lim)
    retro = _num(d.get("retro_value"))
    colour = (item("marking", code) or {}).get("colour", "white")
    if retro is not None:
        mn = val("mk_service", "retro_yellow" if colour.startswith("yellow") else "retro_white")
        if retro < mn:
            add("medium", "condition", "td_f_retro_mk", "mk_service", v=retro, m=mn)
    if d.get("night_visible") == "no":
        dark = attrs.get("street_lighting") == "absent"
        add("high" if dark else "medium", "visibility", "td_f_night", "mk_service")


def _check_visibility(kind, code, d, attrs, add):
    vis = _num(d.get("visibility_m"))
    if vis is not None:
        need, nid = None, None
        if kind == "sign":
            need, nid = val("sg_visibility", "visibility_min_m"), "sg_visibility"
        stop = stopping_distance(attrs.get("speed_limit"))
        if stop and (need is None or stop > need):
            need, nid = stop, "sight_dist"
        if need and vis < need:
            add("high", "visibility", "td_f_vis" if nid == "sg_visibility" else "td_f_vis_stop", nid,
                v=vis, m=need, s=int(_num(attrs.get("speed_limit")) or 0))
    obs = d.get("obstruction", "none")
    if obs in ("partial", "full"):
        cause = d.get("obstruction_cause")
        add("high" if obs == "full" else "medium", "visibility", f"td_f_obs_{obs}",
            "sg_visibility" if kind == "sign" else "mk_service",
            c=opt_label("obstruction_cause", cause) if cause else "—")


def _check_condition(kind, code, d, add):
    cond = d.get("condition", "good")
    if kind == "sign":
        if cond in ("damaged", "bent"):
            days = val("sg_repair", "priority_days" if code in PRIORITY_CODES else "days")
            add("high", "condition", "td_f_damaged", "sg_repair", c=opt_label("condition", cond), d=days)
        elif cond == "dirty":
            add("medium", "condition", "td_f_dirty", "sg_clean")
        elif cond == "faded":
            add("medium", "condition", "td_f_faded", "sg_retro")
        retro, col = _num(d.get("retro_value")), d.get("retro_colour")
        if retro is not None and col:
            mn = val("sg_retro", col)
            if mn is not None and retro < mn:
                add("high" if retro < mn / 2 else "medium", "condition", "td_f_retro_sg", "sg_retro",
                    v=retro, m=mn, c=opt_label("retro_colour", col))
    else:
        if cond in ("damaged", "bent", "faded"):
            add("medium", "condition", "td_f_mk_cond", "mk_service", c=opt_label("condition", cond))
        elif cond == "dirty":
            add("low", "condition", "td_f_mk_cond", "mk_service", c=opt_label("condition", "dirty"))


# ---------------------------------------------------------------- boʻlak

def _has(devs, kind, codes):
    return any(x["kind"] == kind and x["status"] == "present" and any(_code_match(x["code"], c) for c in codes)
               for x in devs)


def _recorded(devs, kind, codes):
    """Inspektor «yoʻq» deb yozib qoʻygan boʻlsa, takroriy topilma chiqarmaymiz."""
    return any(x["kind"] == kind and x["status"] == "missing" and any(_code_match(x["code"], c) for c in codes)
               for x in devs)


def check_section(section, devs):
    """Boʻlak atributlariga koʻra yetishmaydigan va mos kelmaydigan belgi/chiziqlar."""
    a = section["attributes"]
    seq = section["seq"]
    out = []
    # Hech narsa yozilmagan boʻlak hali koʻrikdan oʻtmagan deb hisoblanadi: u yerda «yetishmaydi» deb boʻlmaydi.
    if not section.get("coded") or not devs:
        return out
    rural = _area(a) == "rural"
    sight_poor = a.get("sight_distance") == "poor"

    def need(kind, codes, sev, norm_id, what_key):
        if not _has(devs, kind, codes) and not _recorded(devs, kind, codes):
            out.append(Finding(sev, "missing", "td_f_need", norm_id, kind=kind, code=codes[0], seq=seq,
                               args={"codes": ", ".join(codes), "what": t(what_key)}))

    def conflict(sev, key, norm_id, code, kind="sign", **args):
        out.append(Finding(sev, "conflict", key, norm_id, kind=kind, code=code, seq=seq, args=args))

    pc, it = a.get("ped_crossing", "none"), a.get("intersection_type", "none")
    school = a.get("school_zone", "none") != "none"
    if pc in ("zebra", "refuge", "signalised"):
        need("sign", CROSSING_SIGNS, "high", "i_cross", "td_w_crossing")
        need("marking", CROSSING_MARKS, "high", "mk_zebra", "td_w_crossing")
        if pc == "signalised":
            need("marking", ("1.12",), "medium", "mk_stop_86", "td_w_signal")
        elif rural or sight_poor:
            need("sign", ("1.20",), "high", "w_crossing", "td_w_crossing_ahead")
        if school and not _has(devs, "marking", ("1.14.4",)):
            need("marking", ("1.14.4",), "low", "mk_school", "td_w_school_crossing")
    if school:
        need("sign", ("1.21",), "high", "w_children", "td_w_school")
    if it in ("3_sig", "4_sig"):
        need("marking", ("1.12",), "medium", "mk_stop_86", "td_w_signal")
        if rural or sight_poor:
            need("sign", ("1.8",), "medium", "w_signals", "td_w_signal_ahead")
    if it in ("3_unsig", "4_unsig"):
        prio = ("2.1", "2.3.1", "2.3.2", "2.3.3", "2.4", "2.5", "1.6")
        if not _has(devs, "sign", prio) and not _recorded(devs, "sign", prio):
            if rural or sight_poor:
                need("sign", ("1.6",), "medium", "w_equal", "td_w_equal")
            else:
                out.append(Finding("low", "missing", "td_f_no_priority", "p_main", kind="sign", code="2.1", seq=seq))
    if it == "roundabout":
        need("sign", ("4.3",), "medium", "m_round", "td_w_round")
        if rural or sight_poor:
            need("sign", ("1.7",), "medium", "w_round", "td_w_round_ahead")
    curv = a.get("curvature", "straight")
    if curv in ("sharp", "very_sharp"):
        need("sign", ("1.11.1", "1.11.2", "1.12.1", "1.12.2"), "medium", "w_bend", "td_w_bend")
        if curv == "very_sharp":
            need("sign", CHEVRONS, "low", "w_chevron", "td_w_chevron")
    n_chev = sum(1 for x in devs if x["kind"] == "sign" and x["status"] == "present" and x["code"] in CHEVRONS)
    if 0 < n_chev < val("w_chevron", "min_count"):
        conflict("medium", "td_f_chevron_few", "w_chevron", CHEVRONS[0], n=n_chev, m=val("w_chevron", "min_count"))
    if a.get("bus_stop") == "yes":
        need("sign", ("5.12",), "medium", "i_bus", "td_w_bus")
        need("marking", ("1.17",), "low", "mk_busstop", "td_w_bus")
    if a.get("bicycle_facility") == "off_road":
        need("sign", ("4.5", "4.6.1", "4.6.3", "4.6.5"), "low", "m_bike", "td_w_bike")
    if not rural or a.get("aadt") not in (None, "lt5k"):
        need("marking", ("1.1", "1.2", "1.3", "1.5", "1.11"), "medium", "mk_required", "td_w_long_marking")
    # Joyga mos kelmaydiganlar (haydovchini chalgʻitadi)
    if _has(devs, "sign", ("4.3",)) and it != "roundabout":
        conflict("medium", "td_c_round", "m_round", "4.3")
    if (_has(devs, "sign", CROSSING_SIGNS) or _has(devs, "marking", CROSSING_MARKS)) and pc in ("none", "grade_sep"):
        conflict("high", "td_c_crossing", "i_cross", "5.16.1")
    if _has(devs, "sign", ("1.8",)) and it not in ("3_sig", "4_sig") and pc != "signalised":
        conflict("medium", "td_c_signal", "w_signals", "1.8")
    if _has(devs, "sign", ("1.11.1", "1.11.2", "1.12.1", "1.12.2")) and curv == "straight":
        conflict("low", "td_c_bend", "w_bend", "1.11.1")
    if (_has(devs, "sign", ("5.12",)) or _has(devs, "marking", ("1.17",))) and a.get("bus_stop") != "yes":
        conflict("low", "td_c_bus", "i_bus", "5.12")
    if _has(devs, "sign", ("1.21",)) and not school:
        conflict("low", "td_c_school", "w_children", "1.21")
    sl = _num(a.get("speed_limit"))
    for x in devs:
        if x["kind"] == "sign" and x["code"] == "3.24" and x["status"] == "present":
            shown = _num(x["data"].get("shown_value"))
            if shown is not None and sl is not None and shown != sl:
                out.append(Finding("medium", "conflict", "td_c_speed", "r_zone", kind="sign", code="3.24", seq=seq,
                                   device_id=x["id"], args={"v": int(shown), "s": int(sl)}))
    # Ustunlik belgilari bir-biriga zid
    for side in OPTIONS["side"]:
        on = [x for x in devs if x["kind"] == "sign" and x["status"] == "present" and x["data"].get("side", "right") == side]
        codes = {x["code"] for x in on}
        if "2.1" in codes and codes & {"2.4", "2.5"}:
            pos = {}
            for x in on:
                pos.setdefault(x["code"], []).append(_num(x["data"].get("pos_m")) or 0)
            if any(abs(p1 - p2) <= 5 for p1 in pos["2.1"] for c in ("2.4", "2.5") for p2 in pos.get(c, [])):
                conflict("high", "td_c_priority", "p_main", "2.1")
    return out


# ---------------------------------------------------------------- yoʻl

def _abs_pos(dev):
    return (dev.get("section_start_m") or 0) + (_num(dev["data"].get("pos_m")) or 0)


def check_cluster(devs, sections_by_id):
    """Bir koʻndalang kesimdagi belgilar soni va ketma-ket belgilar orasidagi masofa (butun yoʻl boʻyicha)."""
    out = []
    signs = [x for x in devs if x["kind"] == "sign" and x["status"] == "present" and not x["code"].startswith("7.")]
    mx = val("sg_cluster", "max_per_section")
    for side in OPTIONS["side"]:
        s = sorted((x for x in signs if x["data"].get("side", "right") == side), key=_abs_pos)
        i = 0
        while i < len(s):
            j = i
            while j + 1 < len(s) and _abs_pos(s[j + 1]) - _abs_pos(s[i]) <= 1:
                j += 1
            grp = s[i:j + 1]
            if len({x["code"] for x in grp}) > mx:
                out.append(Finding("medium", "placement", "td_f_cluster", "sg_cluster", kind="sign", code=grp[0]["code"],
                                   seq=grp[0]["seq"], args={"n": len({x['code'] for x in grp}), "m": mx}))
            if j + 1 < len(s):
                nxt = s[j + 1]
                gap = _abs_pos(nxt) - _abs_pos(s[j])
                attrs = sections_by_id[nxt["section_id"]]["attributes"]
                mn = val("sg_cluster", "spacing_rural_m" if _area(attrs) == "rural" else "spacing_urban_m")
                both_chev = nxt["code"] in CHEVRONS and s[j]["code"] in CHEVRONS
                if both_chev and gap > val("w_chevron", "max_gap_m"):
                    out.append(Finding("medium", "placement", "td_f_chevron_gap", "w_chevron", kind="sign",
                                       code=nxt["code"], seq=nxt["seq"], device_id=nxt["id"],
                                       args={"v": round(gap, 1), "m": val("w_chevron", "max_gap_m")}))
                elif not both_chev and gap < mn and attrs.get("intersection_type", "none") == "none" and attrs.get("bus_stop") != "yes":
                    out.append(Finding("low", "placement", "td_f_spacing", "sg_cluster", kind="sign", code=nxt["code"],
                                       seq=nxt["seq"], device_id=nxt["id"],
                                       args={"a": s[j]["code"], "b": nxt["code"], "v": round(gap, 1), "m": mn}))
            i = j + 1
    return out


def audit_road(road_id):
    """Butun yoʻl: (topilmalar roʻyxati, belgi/chiziqlar roʻyxati)."""
    from . import db
    sections = db.get_sections(road_id)
    by_id = {s["id"]: s for s in sections}
    devs = db.road_devices(road_id)
    per_sec = {}
    for x in devs:
        per_sec.setdefault(x["section_id"], []).append(x)
    out = []
    for s in sections:
        sd = per_sec.get(s["id"], [])
        for x in sd:
            out += check_device(x, s["attributes"])
        out += check_section(s, sd)
    out += check_cluster(devs, by_id)
    order = {k: i for i, k in enumerate(SEVERITIES)}
    out.sort(key=lambda f: (order[f.severity], f.seq or 0))
    return out, devs


def audit_section(section, devs):
    out = []
    for x in devs:
        out += check_device(dict(x, seq=section["seq"]), section["attributes"])
    out += check_section(section, devs)
    order = {k: i for i, k in enumerate(SEVERITIES)}
    return sorted(out, key=lambda f: order[f.severity])


def inspected_sections(road_id):
    """Kamida bitta yozuvi bor boʻlaklar raqamlari (koʻrikdan oʻtgan)."""
    from . import db
    return sorted({x["seq"] for x in db.road_devices(road_id)})


def summary(findings):
    res = {s: 0 for s in SEVERITIES}
    for f in findings:
        res[f.severity] += 1
    return res
