@echo off
REM Chrome startup script with CDP enabled for automation

set PROFILE_DIR=%USERPROFILE%\chrome_profile_automation
set CDP_PORT=9222

echo Starting Chrome with CDP enabled...
echo Profile: %PROFILE_DIR%
echo Port: %CDP_PORT%
echo.

REM Start Chrome with CDP
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=%CDP_PORT% --user-data-dir="%PROFILE_DIR%" --disable-extensions-except=
    echo Chrome started successfully.
) else if exist "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" --remote-debugging-port=%CDP_PORT% --user-data-dir="%PROFILE_DIR%" --disable-extensions-except=
    echo Chrome started successfully.
) else (
    echo ERROR: Chrome not found!
    pause
    exit /b 1
)

echo Keep this window open during pipeline execution.
echo.
echo Next steps:
echo 1. Login to https://www.ozon.ru
echo 2. Login to https://mpstats.io
echo 3. Run pipeline: python -m src.main --input-file data/in/input.xlsx
echo.
