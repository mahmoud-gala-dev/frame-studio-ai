@echo off
cd /d "%~dp0"
where ffmpeg >nul 2>&1 || (echo Install FFmpeg and add it to PATH & pause & exit /b 1)
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
start "" http://127.0.0.1:8765
.venv\Scripts\python.exe -m uvicorn studio.app:app --host 127.0.0.1 --port 8765
pause
