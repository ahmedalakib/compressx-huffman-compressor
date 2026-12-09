@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo Python 3.11 or newer is required.
        echo Install Python from https://www.python.org/downloads/
        echo and enable "Add Python to PATH" during installation.
        pause
        exit /b 1
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating the CompressX virtual environment...
    if exist "py.ini" del "py.ini"
    py -3.12 -m venv .venv 2>nul
    if errorlevel 1 (
        py -3.11 -m venv .venv 2>nul
    )
    if errorlevel 1 (
        python -m venv .venv
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo Could not create the Python virtual environment.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
)

start "" "http://127.0.0.1:5000"
".venv\Scripts\python.exe" app.py

if errorlevel 1 (
    echo CompressX stopped unexpectedly.
    pause
)
endlocal
