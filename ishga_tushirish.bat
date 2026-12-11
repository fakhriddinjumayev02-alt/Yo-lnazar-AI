@echo off
REM Yolnazar AI ni ishga tushirish (Anaconda Prompt ichida yoki conda PATH da bo'lsa)
cd /d "%~dp0"
python -m streamlit run app.py
pause
