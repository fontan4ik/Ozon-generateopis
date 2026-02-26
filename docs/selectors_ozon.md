# Ozon UI Selectors

## Search Results Page

### Search Input
- Element: Search textbox
- Selectors:
  - `[role="textbox"][name="Искать на Ozon"]`
- Fallbacks:
  - `input[placeholder*="Искать"]`
- Notes: Primary search input on homepage

### Search Button
- Element: Search button
- Selectors:
  - `[role="button"][name="Поиск"]`
- Fallbacks:
  - `button[type="submit"]`
- Notes: Located next to search input

### Product Cards in Search Results
- Element: Product links
- Selectors:
  - `a[href*="/product/"]` (in search results container)
- Fallbacks:
  - `.item-card a` or `.tile a`
- Notes: Each card contains product name, price, and rating

### Product URL Pattern
- Pattern: `/product/[product-name]-[sku]/`
- Example: `/product/lampochka-svetodiodnaya-e27-20-vt-dnevnoy-svet-4-sht-176074685/`
- Notes: SKU is the last numeric part of URL

## Product Page

### Product Title
- Element: Main product heading
- Selectors:
  - `h1` or `h1[class*="title"]`
- Fallbacks:
  - `[data-widget="webProductHeading"] h1`
- Notes: Contains full product name

### SKU Button
- Element: SKU display button
- Selectors:
  - `button:has-text("Артикул:")`
- Fallbacks:
  - `[data-widget="webArticle"]`
- Notes: Button text format: "Артикул: 176074685"

### Seller Name
- Element: Seller info section
- Selectors:
  - Text within `[data-widget="webSeller"]` or `div:has-text("Магазин")`
- Fallbacks:
  - Seller info div in sidebar
- Notes: Example: "ООО \"Меркурий трейд...""

### "Other Sellers" Button
- Element: Button to view other sellers
- Selectors:
  - `button:has-text("У других продавцов")`
- Fallbacks:
  - `a[href*="from_sku="]`
- Notes: Opens list of other sellers for this product

## Seller List (Multiple Sellers)

### Seller Card
- Element: Individual seller entry
- Selectors:
  - `.seller-item` or `div[class*="seller"]`
- Fallbacks:
  - List items in other sellers modal
- Notes: Each contains seller name, price, and delivery info

### Seller Name in List
- Element: Seller name text
- Selectors:
  - `.seller-name` or text content of seller card
- Fallbacks:
  - First strong text in seller card
- Notes: Trim whitespace and normalize case

## Verification Status

- Search page: **VERIFIED** - 2025-01-28
- Product page: **VERIFIED** - 2025-01-28
- Seller extraction: **VERIFIED** - 2025-01-28

## Notes on Variability

- Product URL structure is stable (slug + SKU)
- SKU is always available in URL and on product page
- Seller info may appear in different locations (sidebar vs button)
- "Артикул:" text is consistent Russian label

## Additional Selectors to Research

- Category navigation filters (left sidebar)
- Sort options
- Pagination controls
- "Оригинал" / "Не оригинал" badges
