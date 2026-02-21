@echo off
echo Starting Hardware API Server...
cd /d "%~dp0"
call .venv\Scripts\python.exe -m uvicorn backend:app --host 0.0.0.0 --port 8000 --reload
pause
