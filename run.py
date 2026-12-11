"""Spyder (yoki istalgan Python) dan ishga tushirish: shu faylni oching va F5 bosing.

Dastur brauzerda http://localhost:8501 manzilida ochiladi.
Toʻxtatish uchun Spyder konsolida qizil toʻrtburchak (Stop) tugmasini yoki Ctrl+C ni bosing.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    cmd = [sys.executable, "-m", "streamlit", "run", os.path.join(HERE, "app.py")]
    print("Ishga tushirilmoqda:", " ".join(cmd))
    try:
        subprocess.run(cmd, cwd=HERE, check=False)
    except KeyboardInterrupt:
        print("Toʻxtatildi.")
