# Ozon Automation Pipeline

Automated pipeline for SEO optimization on Ozon marketplace. Collects competitor data from Ozon and MPSTATS, generates SEO descriptions using OpenRouter AI, and updates product descriptions via Ozon Seller API.

## Overview

The pipeline processes products from an Excel file and performs these steps for each SKU:
1. Searches Ozon for competitors based on category
2. Extracts 3 unique competitor SKUs from different sellers
3. Builds keyword expansion report via MPSTATS UI
4. Filters keywords by frequency (>= 2000 on Wildberries)
5. Generates SEO description using OpenRouter (DeepSeek model)
6. Optionally updates description via Ozon Seller API

## Architecture

```
Input Excel → Ozon UI (competitors) → MPSTATS UI → OpenRouter → Ozon API → Output Excel
```

### Tech Stack
- **Language**: Python 3.11+
- **Browser Automation**: Playwright with CDP (connects to running Chrome)
- **Data Processing**: pandas, openpyxl
- **AI Generation**: OpenRouter API (DeepSeek model)
- **API Integration**: Ozon Seller API

## Quick Start

See [README_run.md](README_run.md) for detailed setup and execution instructions.

### Prerequisites
- Python 3.11+
- Chrome browser
- Ozon and MPSTATS accounts
- API keys (OpenRouter, Ozon Seller)

### Installation
```bash
pip install -r requirements.txt
```

### Setup
1. Copy `.env.example` to `.env` and add your API keys
2. Start Chrome with CDP: `scripts/start_chrome_cdp.bat` (Windows)
3. Login to Ozon and MPSTATS in Chrome
4. Create input Excel at `data/in/input.xlsx`

### Run
```bash
python -m src.main --input-xlsx data/in/input.xlsx --limit 1 --no-upload
```

## Project Structure

```
ozon-automation/
├── src/
│   ├── main.py                 # CLI entry point
│   ├── selectors_ozon.py       # Ozon UI selectors
│   ├── selectors_mpstats.py    # MPSTATS UI selectors
│   └── modules/
│       └── browser.py          # CDP browser manager
├── tests/                      # Unit and integration tests
│   ├── fixtures/               # Test data (CSV, Excel)
│   ├── conftest.py            # Pytest configuration
│   └── test_unit.py            # Unit tests
├── data/
│   ├── in/                     # Input files
│   ├── out/                    # Output artifacts per SKU
│   └── tmp/                    # Temporary files
├── docs/                       # Documentation
├── logs/                       # JSONL execution logs
├── scripts/
│   └── start_chrome_cdp.bat    # Chrome startup script
├── AGENTS.md                   # Guidelines for AI agents
├── requirements.txt            # Python dependencies
└── .env.example                # Environment variables template
```

## Configuration

See `.env.example` for required environment variables:
- `OPENROUTER_API_KEY`: OpenRouter API key for AI generation
- `OZON_CLIENT_ID`: Ozon Seller API client ID
- `OZON_API_KEY`: Ozon Seller API key
- `CDP_URL`: Chrome CDP URL (default: `http://localhost:9222`)
- `RUN_HEADLESS`: Run headless mode (default: `false`)

## Output

- `data/out/daily_<date>.xlsx`: Daily progress report per SKU
- `data/out/<date>/<sku>/`: Artifacts for each processed SKU
  - `competitors.json`: Competitor data
  - `mpstats.csv`: Raw keyword expansion report
  - `keywords.txt`: Filtered keywords
  - `prompt.txt`: AI prompt
  - `description.txt`: Generated SEO description
  - `debug/`: Screenshots on errors
- `logs/run_<date>.jsonl`: Detailed execution log

## Development

See [AGENTS.md](AGENTS.md) for development guidelines, coding standards, and MCP tool usage rules.

### Running Tests
```bash
pytest tests/ -v
```

### Linting
```bash
ruff check src/ tests/
```

## Safety Features

- **Dry run mode**: Default behavior (`--no-upload`)
- **Confirmation required**: API uploads only with `--confirm-upload`
- **Secret masking**: API keys never logged or displayed
- **Incremental saves**: Daily Excel updated after each step
- **Error screenshots**: Automatic capture on failures

## License

Internal automation tool.

## Support

For development issues, see [AGENTS.md](AGENTS.md).
For usage questions, see [README_run.md](README_run.md).
