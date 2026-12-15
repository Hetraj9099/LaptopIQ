@echo off
setlocal
cd /d "%~dp0"
title LaptopIQ
if exist ".venv\Scripts\python.exe" goto packages

echo Setting up LaptopIQ. Python 3.12 is recommended.
py -3.12 --version >nul 2>&1
if errorlevel 1 (
    python -m venv .venv
) else (
    py -3.12 -m venv .venv
)
if errorlevel 1 goto failed

:packages
if exist ".venv\laptopiq-ready.txt" goto run
echo Installing packages for the first run. This needs an internet connection.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Ready > ".venv\laptopiq-ready.txt"

:run
echo Starting LaptopIQ. Press Ctrl+C to stop the server.
".venv\Scripts\python.exe" -m streamlit run app.py --server.headless false
if not errorlevel 1 exit /b 0

:failed
echo Could not start LaptopIQ. Please check the error above and see README.md.
pause
exit /b 1
