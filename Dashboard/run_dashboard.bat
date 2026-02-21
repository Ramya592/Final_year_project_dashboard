@echo off
echo Starting Fault Detection Dashboard...
cd /d "%~dp0"
call .venv\Scripts\python.exe -m streamlit run app.py
pause
