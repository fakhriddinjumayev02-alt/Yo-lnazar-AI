"""Yoʻllar (papkalar) va sozlamalar.

Serverga koʻchirishda faqat muhit oʻzgaruvchilarini oʻzgartirish kifoya:
  YOLNAZAR_DB      — maʼlumotlar bazasi fayli (standart: data/yolnazar.db)
  YOLNAZAR_CONFIG  — sozlama (JSON) papkasi (standart: config/)
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = Path(os.environ.get("YOLNAZAR_CONFIG", BASE_DIR / "config"))
DATA_DIR = BASE_DIR / "data"
DB_PATH = Path(os.environ.get("YOLNAZAR_DB", DATA_DIR / "yolnazar.db"))
FONT_DIR = BASE_DIR / "assets" / "fonts"
OVERPASS_URL = os.environ.get("YOLNAZAR_OVERPASS", "https://overpass-api.de/api/interpreter")
SECTION_LENGTH_M = 100
