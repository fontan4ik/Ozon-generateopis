@echo off
echo Test 1: Checking Chrome path...
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    echo Found Chrome in Program Files
    "C:\Program Files\Google\Chrome\Application\chrome.exe" --version
) else (
    echo Chrome not in Program Files
)

echo.
echo Test 2: Trying to start Chrome with CDP...
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%USERPROFILE%\chrome_profile_automation" --disable-extensions-except=
    echo Chrome launch command executed
    pause
)