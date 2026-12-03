@echo off
:: ─────────────────────────────────────────────────────────────
:: YouTube AI Niche Analyzer — One-Click Setup
:: Double-click this file to set up automatic daily reports.
:: This will request Administrator access (required for Task Scheduler).
:: ─────────────────────────────────────────────────────────────

:: ─── Check for admin rights, re-launch elevated if needed ────
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Requesting Administrator access...
    powershell -Command "Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', '\"\"%~f0\"\"' -Verb RunAs -Wait"
    exit /b
)

:: ─── We are admin now ────────────────────────────────────────
cd /d "%~dp0"

echo.
echo ============================================================
echo   YouTube AI Niche Analyzer - Auto Setup
echo   Setting up daily report at 2:00 PM IST
echo ============================================================
echo.

:: ─── Find Python ─────────────────────────────────────────────
:: Try py launcher first (most reliable on Windows)
set "PYTHON_PATH="
where py >nul 2>&1
if %errorlevel% equ 0 (
    for /f "delims=" %%i in ('py -c "import sys; print(sys.executable)"') do set "PYTHON_PATH=%%i"
    goto :python_found
)

:: Try python on PATH
where python >nul 2>&1
if %errorlevel% equ 0 (
    for /f "delims=" %%i in ('where python') do (
        echo %%i | findstr /i "WindowsApps" >nul 2>&1
        if errorlevel 1 (
            set "PYTHON_PATH=%%i"
            goto :python_found
        )
    )
)

:: Try python3 on PATH
where python3 >nul 2>&1
if %errorlevel% equ 0 (
    for /f "delims=" %%i in ('where python3') do set "PYTHON_PATH=%%i"
    goto :python_found
)

echo [ERROR] Python not found! Please install Python first.
echo         Download from: https://www.python.org/downloads/
echo         During install, CHECK 'Add Python to PATH'
pause
exit /b 1

:python_found
echo   Python found: %PYTHON_PATH%
echo   Project dir:  %~dp0
echo.

:: ─── Install dependencies ────────────────────────────────────
echo [1/3] Installing Python dependencies...
"%PYTHON_PATH%" -m pip install -r "%~dp0requirements.txt" --quiet
echo   Done.
echo.

:: ─── Create the scheduled task via PowerShell ────────────────
echo [2/3] Creating Windows Scheduled Task...
powershell -ExecutionPolicy Bypass -File "%~dp0setup_windows_task.ps1"
echo.

:: ─── Test run ────────────────────────────────────────────────
echo [3/3] Doing a quick test...
"%PYTHON_PATH%" -c "from config import YOUTUBE_API_KEY, EMAIL_ADDRESS; print('  API Key:', 'OK' if YOUTUBE_API_KEY else 'MISSING!'); print('  Email:', 'OK' if EMAIL_ADDRESS else 'MISSING!')"
echo.

echo ============================================================
echo   SETUP COMPLETE!
echo.
echo   Your daily YouTube report is now automated:
echo   - Report time: 2:00 PM IST every day
echo   - If laptop is OFF at 2 PM, report sends on next boot
echo   - Reports will never duplicate (max 1 per day)
echo.
echo   To send a report right now, run:
echo     python scheduler.py --force
echo.
echo   To check logs:
echo     type scheduler.log
echo ============================================================
echo.
pause
