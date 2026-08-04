@echo off
cd /d "%~dp0backend"
echo Starting FastAPI backend on http://localhost:8000
echo.
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pause
