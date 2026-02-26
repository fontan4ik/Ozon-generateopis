# Ozon Automation Pipeline - Quick Start

## Prerequisites

1. Python 3.11+ installed
2. Chrome browser with remote debugging enabled
3. Active accounts on Ozon and MPSTATS

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

Edit `.env` and add:
- `OPENROUTER_API_KEY`: Your OpenRouter API key
- `OZON_CLIENT_ID`: Your Ozon Seller API client ID
- `OZON_API_KEY`: Your Ozon Seller API key
- `CDP_URL`: Default `http://localhost:9222` (no change needed)
- `RUN_HEADLESS`: Set to `true` for headless mode

### 3. Start Chrome with CDP

Run the Chrome startup script (on Windows):

```bash
scripts/start_chrome_cdp.bat
```

Or manually start Chrome with:
```
chrome.exe --remote-debugging-port=9222 --user-data-dir="C:\chrome_profile_automation"
```

### 4. Login to Services

In the opened Chrome browser:
1. Login to [Ozon](https://www.ozon.ru)
2. Login to [MPSTATS](https://mpstats.io)

Keep this Chrome window open!

### 5. Prepare Input File

You can use either **CSV** or **Excel** format.

#### Option A: Create CSV manually

Create `data/in/input.csv` with columns:
- `ozon_sku`: Your product SKU
- `name`: Product name
- `category`: Search category for finding competitors

Example (comma-separated):
```csv
ozon_sku,name,category
SKU001,Wireless Mouse,мыши компьютерные
SKU002,USB-C Hub,хабы usb
```

Example (semicolon-separated):
```csv
ozon_sku;name;category
SKU001;Wireless Mouse;мыши компьютерные
SKU002;USB-C Hub;хабы usb
```

#### Option B: Convert Seller CSV

If you have seller CSV from Ozon (e.g., `seller_products-seller-*.csv`):

```bash
python scripts/convert_seller_csv.py [path/to/seller_products.csv]
```

This creates `data/in/input.csv` automatically.

#### Option C: Use Excel

Create `data/in/input.xlsx` with same columns as CSV:
| ozon_sku | name | category |
|----------|------|----------|
| SKU001   | Wireless Mouse | мыши компьютерные |

### 6. Run the Pipeline

**Dry run with CSV input (no API uploads):**
```bash
python -m src.main --input-file data/in/input.csv --limit 1 --no-upload
```

**Dry run with Excel input:**
```bash
python -m src.main --input-file data/in/input.xlsx --limit 1 --no-upload
```

**Full run with upload (requires `--confirm-upload`):**
```bash
python -m src.main --input-file data/in/input.csv --confirm-upload
```

## Command Line Options

- `--input-file`: Path to input file (CSV or Excel) - **required**
- `--date`: Custom date for output folder (default: today)
- `--limit`: Process only N SKUs (for testing)
- `--no-upload`: Skip Ozon API upload (dry run)
- `--confirm-upload`: Enable actual API uploads (safety flag)

## Output

After running, check:
- `data/out/daily_<date>.xlsx`: Daily progress report
- `data/out/<date>/<sku>/`: Artifacts per SKU (CSV, keywords, description, screenshots)
- `logs/run_<date>.jsonl`: Detailed execution log

## Troubleshooting

- **CDP connection failed**: Ensure Chrome is running with `--remote-debugging-port=9222`
- **Not logged in**: Check Ozon/MPSTATS sessions in Chrome
- **API key errors**: Verify `.env` file contains valid keys
- **File not found**: Ensure input file path is correct (relative to project root)
- **CSV parsing error**: Check separator (comma vs semicolon) is correct

## Support

See `AGENTS.md` for development guidelines.
See `docs/input_format.md` for detailed input format specification.
See `docs/` for API documentation and selectors.
