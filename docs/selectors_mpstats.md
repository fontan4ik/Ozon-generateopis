# MPSTATS UI Selectors

## Query Expansion Page

### URL
- Path: `/seo/keywords/expanding`
- Notes: Main tool for expanding search queries

### Input Field
- Element: Multi-line textarea for SKU/links input
- Selectors:
  - `textarea[placeholder*="Введите"]`
- Fallbacks:
  - `[data-widget="query-input"] textarea`
- Notes: Accepts up to 1000 SKUs or links, one per line

### Toggle Buttons (Search Parameters)
- Element: Search type toggles
- Selectors:
  - `button:has-text("Товары")` - Product mode
  - `button:has-text("Запросы")` - Query mode
  - `button:has-text("Слова")` - Keyword mode
- Fallbacks:
  - `.tab-button` or `[role="tab"]`
- Notes: Select what to search for (products, queries, keywords)

### "Add Similar Products" Checkbox
- Element: Toggle for adding similar products
- Selectors:
  - `input[type="checkbox"]` near text "Добавить похожие товары"
- Fallbacks:
  - `label:has-text("Добавить похожие товары") input`
- Notes: Enables analysis of similar products from competitors

### "Collect Queries" Button
- Element: Main action button to run analysis
- Selectors:
  - `button:has-text("Подобрать запросы")`
- Fallbacks:
  - `button[type="submit"]` or `.btn-primary`
- Notes: Triggers the analysis and shows results

## Results Page

### Export Button
- Element: Button to export results as CSV
- Selectors:
  - `button:has-text("Экспорт")`
- Fallbacks:
  - `button:has-text("Скачать")` or `.export-btn`
- Notes: Downloads CSV with expanded keywords

### Results Table
- Element: Table with keyword results
- Selectors:
  - `table.results-table` or `[data-widget="results-table"]`
- Fallbacks:
  - `.table` or `.keyword-list`
- Notes: Contains keywords, frequencies, and statistics

## Platform Selection
- Element: Platform toggle
- Selectors:
  - `button:has-text("Wildberries")`
  - `button:has-text("OZON")`
- Fallbacks:
  - `[data-platform="wb"]` or `[data-platform="oz"]`
- Notes: Select which marketplace to analyze

## Verification Status

- Query expansion page: **VERIFIED** - 2025-01-28
- Input fields: **VERIFIED** - 2025-01-28
- Export functionality: **NEEDS VERIFICATION** - 2025-01-28

## Notes on Functionality

- Tool analyzes up to 1000 SKUs/links at once
- Similar products feature expands analysis with competitor data
- Results include search queries with frequency data
- CSV export contains keywords with monthly search volume
