# Chrome CDP Setup Guide

## Quick Start

1. **Start Chrome with CDP** (run from project root):
   ```bash
   scripts/start_chrome_cdp.bat
   ```

2. **Login to services** in the opened Chrome:
   - Ozon: https://www.ozon.ru
   - MPSTATS: https://mpstats.io (login: ntc-es@yandex.ru)

3. **Run pipeline**:
   ```bash
   python -m src.main --input-xlsx data/in/input.xlsx --limit 2 --no-upload
   ```

## Troubleshooting

### Chrome won't start
- Check if Chrome is already running: close all Chrome windows first
- Verify Chrome executable path in `.bat` file

### Can't connect to CDP
- Verify Chrome is running with correct port: check URL bar for `localhost:9222`
- Try restarting Chrome with the `.bat` file

### MPSTATS shows login screen
- You need to login manually in the Chrome window
- Keep the browser open - don't close it during pipeline run

## Chrome Profile Location

The automation profile is stored at:
```
%USERPROFILE%\chrome_profile_automation
```

## Port Configuration

Default CDP port: `9222`

To change, update:
1. `.bat` file: `--remote-debugging-port=9222`
2. `.env` file: `CDP_URL=http://localhost:9222`

## Requirements

- Google Chrome (recommended) or Microsoft Edge Chromium
- Windows OS (for `.bat` script)
- For Linux/Mac: manually start Chrome with CDP flags:
  ```bash
  google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome_profile_automation
  ```
