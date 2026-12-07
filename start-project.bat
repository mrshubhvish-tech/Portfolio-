@echo off
cd /d "%~dp0"

netstat -ano | findstr /C:"127.0.0.1:5000" >nul
if errorlevel 1 (
    start "Portfolio Flask Server" "%~dp0.venv\Scripts\python.exe" "%~dp0app.py"
    echo Starting the portfolio at http://127.0.0.1:5000
) else (
    echo Portfolio is already running at http://127.0.0.1:5000
)
