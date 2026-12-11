"""JSON sozlama fayllarini oʻqish."""
import json
from functools import lru_cache

from .settings import CONFIG_DIR


def _load(name):
    with open(CONFIG_DIR / name, encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=None)
def attributes():
    return _load("attributes.json")


@lru_cache(maxsize=None)
def factors():
    return _load("irap_factors.json")


@lru_cache(maxsize=None)
def bands():
    return _load("star_bands.json")


@lru_cache(maxsize=None)
def countermeasures():
    data = _load("countermeasures.json")
    prices_file = CONFIG_DIR / "countermeasure_prices.json"
    if prices_file.exists():
        with open(prices_file, encoding="utf-8") as f:
            prices = json.load(f)
        for cm in data["countermeasures"]:
            if prices.get(cm["id"]) is not None:
                cm["cost_som"] = prices[cm["id"]]
    return data


@lru_cache(maxsize=None)
def ai_mapping():
    return _load("ai_mapping.json")


@lru_cache(maxsize=None)
def traffic_devices():
    """Yoʻl belgilari, yotiq chiziqlar, meʼyorlar va manbalar katalogi."""
    return _load("traffic_devices.json")


def save_prices(prices: dict):
    with open(CONFIG_DIR / "countermeasure_prices.json", "w", encoding="utf-8") as f:
        json.dump(prices, f, ensure_ascii=False, indent=2)
    countermeasures.cache_clear()


def attr_index():
    return {a["key"]: a for a in attributes()["attributes"]}


def defaults():
    return {a["key"]: a["default"] for a in attributes()["attributes"]}


def option_label(key, code):
    from .i18n import L
    a = attr_index().get(key)
    if not a or a["type"] != "select":
        return str(code)
    for o in a["options"]:
        if o["code"] == code:
            return L(o)
    return str(code)


def attr_label(key):
    from .i18n import L
    a = attr_index().get(key)
    return L(a) if a else key


def reload_all():
    for fn in (attributes, factors, bands, countermeasures, ai_mapping, traffic_devices):
        fn.cache_clear()
