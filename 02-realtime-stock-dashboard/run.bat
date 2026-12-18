@echo off
cd /d "%~dp0"
echo Starting Real-Time Stock Market Dashboard (Streamlit)...
python -m streamlit run app.py
pause
