"""Ozon UI selectors.

All selectors are verified via Playwright MCP and documented in docs/selectors_ozon.md
"""

SEARCH_INPUT = "input[placeholder*='Поиск']"
SEARCH_BUTTON = "button[type='submit']"

PRODUCT_CARD = "div[data-widget='searchResultsV2'] div[data-widget='webGeneralListing'] a"
PRODUCT_CARD_LINK = "a[href*='/product/']"

SELLER_NAME = "div[data-widget='webRetailItemSeller'] span, a[href*='/seller/']"
SELLER_NAME_ALT = ".ts-descriptionseller-link"

SKU_IN_CARD = "span[data-widget='webProduct sku'], .web-product-sku"
SKU_IN_CARD_ALT = "[data-widget='webGeneralRating'] + *"

NEXT_PAGE_BUTTON = "a[rel='next']"
PRODUCT_PRICE = "span.ts-Headline-3, .tsHeadline500"

POPUP_CLOSE = ".modal-close, [data-widget='modalClose'], button[aria-label='Закрыть']"
