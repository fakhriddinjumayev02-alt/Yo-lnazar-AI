"""AI aniqlash moduli uchun ulanish nuqtasi (HOOK).

Hozir AI yoʻq: dastur qoʻlda kiritish rejimida ishlaydi. Rasmlar yigʻilib, model oʻqitilgach,
faqat shu fayldagi `detect_section` funksiyasi toʻldiriladi; qolgan dastur (baho, xarita,
hisobot) oʻzgarmaydi, chunki AI ham xuddi shu boʻlak atributlarini qaytaradi.

Rejadagi oqim:
    video + GPS -> kadrlar (~har 10 m) -> 100 m boʻlaklarga guruhlash
    -> detect_section(kadrlar) -> obyekt sinflari + ishonch darajasi
    -> map_detections_to_attributes() -> boʻlak atributlari (muhandis tasdiqlaydi)
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .. import configs


@dataclass
class Detection:
    cls: str                 # ai_mapping.json dagi sinf nomi, masalan "crosswalk"
    confidence: float        # 0..1
    side: str | None = None  # "left" / "right" / None
    frame: str | None = None


@dataclass
class DetectionResult:
    detections: list = field(default_factory=list)
    attributes: dict = field(default_factory=dict)
    confidence: dict = field(default_factory=dict)


def is_available() -> bool:
    """AI modeli ulanganmi. Model qoʻshilgach True qaytaradi."""
    return False


def detect_section(frames: list, context: dict | None = None) -> DetectionResult:
    """Boʻlak kadrlarida xavf belgilarini topadi. HALI YOZILMAGAN (keyingi bosqich)."""
    raise NotImplementedError("AI moduli hali ulanmagan. Qoʻlda kiritish rejimidan foydalaning.")


def map_detections_to_attributes(detections: list, min_conf: float = 0.5) -> DetectionResult:
    """AI topgan obyektlarni ai_mapping.json boʻyicha boʻlak atributlariga aylantiradi.

    Bu funksiya hozir ham ishlaydi (sinovlarda tekshiriladi), AI ulangach toʻgʻridan-toʻgʻri qoʻllanadi.
    """
    mapping = configs.ai_mapping()["classes"]
    res = DetectionResult(detections=list(detections))
    for d in detections:
        if d.confidence < min_conf or d.cls not in mapping:
            continue
        m = mapping[d.cls]
        sets = dict(m.get("sets", {}))
        if "sets_side" in m and d.side in ("left", "right"):
            sets[m["sets_side"].format(side=d.side)] = m["value"]
        for k, v in sets.items():
            if d.confidence >= res.confidence.get(k, 0):
                res.attributes[k] = v
                res.confidence[k] = d.confidence
    return res
