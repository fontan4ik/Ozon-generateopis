# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Roadmap Workflow (Source of Truth)

- **Source of truth**: `roadmap.md` in repo root
- **Always read `roadmap.md` first** before starting any work
- **Always work on the FIRST unchecked checkbox (`- [ ]`) top-to-bottom**
- **After meeting Acceptance + running relevant checks, flip ONLY that item to `- [x]`**
- **If new work is discovered, add NEW `- [ ]` items under the same section (don't do hidden scope)**

**Progress tracking**: Keep roadmap.md updated with real progress. No hidden work outside of roadmap items.

## Project Overview

Ozon automation pipeline: Excel → Ozon UI (competitors) → MPSTATS UI → OpenRouter (SEO) → Ozon API (upload).
Language: Python 3.11+ (tested with 3.13).

**Entry Points:**
- CLI: `python -m src.main --input-xlsx data/in/input.xlsx`
- Web UI: `streamlit run src/web_ui.py` (alternative interface)

## Build / Lint / Test Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run CLI
python -m src.main --input-xlsx data/in/input.xlsx --limit 1 --no-upload

# Run Web UI
streamlit run src/web_ui.py

# Run tests
pytest tests/ -v

# Run single test
pytest tests/test_specific_module.py::test_function_name -v

# Linting (if project adds ruff/black/pylint in future)
ruff check src/ tests/
ruff format --check src/ tests/

# Run smoke test (requires Chrome with CDP)
python -m src.main --input-xlsx tests/fixtures/input.xlsx --limit 1 --no-upload
```

## Code Style Guidelines

### Imports and Formatting
- Import order: stdlib → third-party → local (separated by blank lines)
- Use absolute imports: `from src.modules.browser import BrowserManager`
- Format with 4-space indentation, max line length 100
- Type hints required for all public functions: `def func(x: int) -> str:`
- Use f-strings for string interpolation, avoid `format()` or `%`

### Naming Conventions
- Modules/files: `snake_case.py`
- Classes: `PascalCase` (e.g., `OzonCompetitorCollector`)
- Functions/variables: `snake_case`
- Constants: `UPPER_SNAKE_CASE` (e.g., `CDP_URL`)
- Private methods: `_single_underscore_prefix`

### Error Handling
- Always raise specific exceptions, never bare `except:`
- Wrap external API calls in try/except with retry logic (3x max)
- Use status constants from `src/status.py`: `STATUS_OK`, `STATUS_OZON_NO_RESULTS`, etc.
- On UI automation errors: save screenshot, URL, and raise `PipelineStepError`
- Never expose secrets in logs (use mask: `key[:4] + "****" + key[-4:]`)

## Architecture

### Pipeline Flow
```
Input Excel → Ozon UI (competitors) → MPSTATS UI → Keyword Filter → OpenRouter → Ozon API → Output
```

### Key Modules
- **[main.py](src/main.py)**: CLI entry point with argparse, orchestrates pipeline
- **[web_ui.py](src/web_ui.py)**: Streamlit-based web interface (alternative to CLI)
- **[modules/browser.py](src/modules/browser.py)**: Playwright-based browser manager
- **[modules/browser_selenium.py](src/modules/browser_selenium.py)**: Selenium-based browser adapter
- **[modules/ozon_competitor_collector.py](src/modules/ozon_competitor_collector.py)**: Ozon UI competitor extraction
- **[modules/mpstats_runner.py](src/modules/mpstats_runner.py)**: MPSTATS UI automation
- **[modules/keyword_filterer.py](src/modules/keyword_filterer.py)**: CSV parsing and filtering
- **[modules/description_generator.py](src/modules/description_generator.py)**: OpenRouter AI integration
- **[modules/ozon_api_client.py](src/modules/ozon_api_client.py)**: Ozon Seller API client

### Browser Automation (Dual Approach)
The project uses BOTH Playwright and Selenium for different scenarios:
- **Playwright**: Primary browser automation via CDP connection (`modules/browser.py`)
- **Selenium**: Alternative automation via Chrome debugger connection (`modules/browser_selenium.py`, `ozon_selenium.py`)
- Both connect to Chrome CDP at `localhost:9222` (started via `scripts/start_chrome_cdp.bat`)

### Selectors
- Constants in `src/selectors_ozon.py` and `src/selectors_mpstats.py`
- NO raw CSS/XPath in business logic
- Documented in `docs/selectors_ozon.md` and `docs/selectors_mpstats.md`

### Status Constants
All pipeline statuses defined in `src/status.py`:
- Success: `STATUS_OK`, `STATUS_OK_READY_TO_UPLOAD`
- Ozon errors: `STATUS_OZON_NO_RESULTS`, `STATUS_OZON_SKU_NOT_FOUND`, etc.
- MPSTATS errors: `STATUS_MPSTATS_NOT_LOGGED_IN`, `STATUS_MPSTATS_BAD_FORMAT`
- Keyword errors: `STATUS_NO_KEYWORDS`, `STATUS_KEYWORDS_TOO_FEW`
- API errors: `STATUS_OZON_API_ERROR`, `STATUS_OPENROUTER_ERROR`

### Configuration
- Load `.env` at startup via `python-dotenv`
- Required keys validated immediately in `validate_env()`
- Artifacts: all outputs go to `data/out/<date>/<ozon_sku>/`

## MCP Tool Usage Rules

### DDG MCP (Web Research)
- REQUIRED for any new integration: search official docs → fetch_content → save URL to `docs/`
- Priority domains: `docs.ozon.ru`, `wiki.mpstats.io`, `mpstats.io`
- Document findings in `docs/` with specific fields: endpoint, payload, ID requirements, limits
- Example: `docs/ozon_api_mapping.md` contains exact request/response examples

### Playwright MCP (Selectors)
- REQUIRED before fixing any UI selector: test on real page via Playwright MCP
- Document in `docs/selectors_ozon.md` or `docs/selectors_mpstats.md`: Element → 2-3 selectors → fallbacks
- Mark verified selectors with "verified" tag and date
- Always wait for elements via `locator.wait_for()` instead of `time.sleep()`
- On selector failures: capture screenshot, check DOM, update docs

## Testing Strategy

- Unit tests (no browser): Excel parsing, CSV filtering, keyword deduplication, description validation
- Integration smoke: `--limit=1 --no-upload` with real Chrome CDP
- Fixtures: `tests/fixtures/` with sample MPSTATS CSVs (normal, missing column, empty)
- All tests must be runnable without `.env` secrets (mock API calls)

## Security and Secrets

**CRITICAL**: The `.env.example` file currently contains a real OpenRouter API key. When working with secrets:
- All secrets in `.env`: `OPENROUTER_API_KEY`, `OZON_CLIENT_ID`, `OZON_API_KEY`, `CDP_URL`
- Never commit `.env`, only `.env.example`
- Never include real keys in `.env.example` - use placeholders like `your_key_here`
- Mask secrets in logs and error messages
- API uploads require `--confirm-upload` flag (default: dry-run mode)
- `--no-upload` flag skips Ozon API entirely

## Observability and Logging

- JSONL logs: `logs/run_<date>.jsonl` with fields: `run_id`, `ozon_sku`, `step`, `status`, `duration_ms`, `error`
- Daily Excel report: `data/out/daily_<date>.xlsx` tracks progress per SKU with incremental saves
- Log step durations (ms) and counters: `ozon_candidates_count`, `unique_sellers_found`, `keywords_count`
- On any error: save screenshot to `data/out/<date>/<sku>/debug/`, log current URL

## Development Workflow

1. Read `roadmap.md` and work on first unchecked item
2. Use DDG MCP to research new integrations, save docs with verified endpoints
3. Use Playwright MCP to verify UI selectors before coding, update selector docs
4. Add unit tests for pure functions (CSV parsing, filtering)
5. Run smoke test with `--limit=1 --no-upload` before committing
6. Update `CLAUDE.md` if you add new lint/test commands or conventions

## Pipeline Step Responsibilities

- **OzonCompetitorCollector**: search category, extract seller_name + competitor SKU, filter 3 unique sellers
- **MpstatsRunner**: navigate UI, insert SKUs, enable "similar products" + "best in clusters", download CSV
- **KeywordFilterer**: parse CSV, normalize "Частота WB" to numeric (empty→0), filter ≥2000, dedup
- **DescriptionGenerator**: build prompt from keywords, call OpenRouter deepseek, validate length 1000-2000 chars
- **OzonApiClient**: resolve SKU→product_id/offer_id, update description only (respect --confirm-upload)

## Critical Constraints

- Never guess API endpoints: verify via DDG MCP first
- Never hardcode selectors: import from selector modules
- Never skip status codes: log ALL statuses (success/failure) to daily Excel
- Never upload without `--confirm-upload`: default is dry-run
- Never block UI: use async/await patterns, implement timeout handling
