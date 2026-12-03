@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python app.py --port 8765 --open-browser
) else (
    py -3 app.py --port 8765 --open-browser
)
pause
