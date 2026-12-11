"""Choralar (tavsiyalar) va "qoʻllasak nima boʻladi" modellashtirish."""
from . import configs
from .scoring import score_section


def _cond_ok(c, attrs):
    val = attrs.get(c["attr"], configs.defaults().get(c["attr"]))
    if "in" in c:
        return str(val) in c["in"]
    if "gt" in c:
        try:
            return float(val) > c["gt"]
        except (TypeError, ValueError):
            return False
    return True


def applicable(cm, attrs):
    cond = cm.get("condition", {})
    if "all" in cond and not all(_cond_ok(c, attrs) for c in cond["all"]):
        return False
    if "any" in cond and not any(_cond_ok(c, attrs) for c in cond["any"]):
        return False
    return True


def apply(cm, attrs):
    new = dict(attrs)
    for k, v in cm.get("changes", {}).items():
        new[k] = v
    for rule in cm.get("changes_if", []):
        if _cond_ok(rule["if"], attrs):
            new.update(rule["set"])
    for k, mapping in cm.get("map_changes", {}).items():
        cur = str(new.get(k, configs.defaults().get(k)))
        if cur in mapping:
            new[k] = mapping[cur]
    for k, mx in cm.get("numeric_max", {}).items():
        try:
            new[k] = min(float(new.get(k, configs.defaults().get(k))), mx)
        except (TypeError, ValueError):
            new[k] = mx
    return new


def catalog():
    return configs.countermeasures()["countermeasures"]


def by_id(cm_id):
    for cm in catalog():
        if cm["id"] == cm_id:
            return cm
    return None


def apply_many(cm_ids, attrs):
    new = dict(attrs)
    for cid in cm_ids:
        cm = by_id(cid)
        if cm and applicable(cm, new):
            new = apply(cm, new)
    return new


def _gain(before, after):
    """Guruhlar boʻyicha ball kamayishining nisbiy yigʻindisi va yulduz oʻzgarishi."""
    rel, star_gain = 0.0, 0
    for g, b in before.items():
        a = after[g]
        if b.rated and a.rated and b.score:
            rel += max(0.0, (b.score - a.score) / b.score)
            star_gain += (a.stars or 0) - (b.stars or 0)
    return rel, star_gain


def recommend(attrs, top=5):
    """Boʻlak uchun mos choralarni samarasi boʻyicha tartiblab qaytaradi."""
    before = score_section(attrs)
    out = []
    for cm in catalog():
        if not applicable(cm, attrs):
            continue
        after = score_section(apply(cm, attrs))
        rel, star_gain = _gain(before, after)
        if rel <= 0.001:
            continue
        out.append({"cm": cm, "relative_gain": rel, "star_gain": star_gain, "after": after})
    out.sort(key=lambda r: (r["star_gain"], r["relative_gain"]), reverse=True)
    return out[:top]
