"""Koʻp tillilik: oʻzbek (uz), ingliz (en), rus (ru).

Interfeys matnlari locales/<til>.json fayllarida turadi. Yangi til qoʻshish uchun shu papkaga
yangi fayl qoʻshib, LANGUAGES roʻyxatiga yozish kifoya. Sozlama fayllaridagi nomlar
(atributlar, avariya turlari, choralar) esa label_uz / label_en / label_ru maydonlarida turadi.
"""
from __future__ import annotations

import contextvars
import json
from functools import lru_cache

from .settings import BASE_DIR

LANGUAGES = {"uz": "Oʻzbekcha", "en": "English", "ru": "Русский"}
DEFAULT = "uz"
_current = contextvars.ContextVar("yolnazar_lang", default=DEFAULT)


def set_lang(lang: str):
    _current.set(lang if lang in LANGUAGES else DEFAULT)


def get_lang() -> str:
    return _current.get()


@lru_cache(maxsize=None)
def _strings(lang):
    path = BASE_DIR / "locales" / f"{lang}.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def t(key: str, lang: str | None = None, **kw) -> str:
    """Matnni joriy tilda qaytaradi. Topilmasa oʻzbekchasi, u ham boʻlmasa kalitning oʻzi."""
    lang = lang or get_lang()
    s = _strings(lang).get(key) or _strings(DEFAULT).get(key) or key
    return s.format(**kw) if kw else s


def L(obj: dict | None, field: str = "label", lang: str | None = None) -> str:
    """Sozlama obyektidagi koʻp tilli maydonni oladi: label_en, label_ru, label_uz."""
    if not obj:
        return ""
    lang = lang or get_lang()
    return obj.get(f"{field}_{lang}") or obj.get(f"{field}_{DEFAULT}") or obj.get(field) or ""


def fmt_num(x, decimals=0):
    s = f"{x:,.{decimals}f}"
    if get_lang() == "en":
        return s
    return s.replace(",", " ").replace(".", ",")
