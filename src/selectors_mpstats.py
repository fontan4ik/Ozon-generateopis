"""MPSTATS UI selectors.

All selectors are verified via Playwright MCP and documented in docs/selectors_mpstats.md
"""

MAIN_MENU = "nav[role='navigation'], .navbar, header nav"
MENU_SEO = "a[href*='seo'], .menu-item:has-text('SEO')"
MENU_QUERY_EXPANSION = "a[href*='extension'], .menu-item:has-text('Расширение запросов')"

SKU_INPUT_AREA = "textarea[name*='sku'], textarea[placeholder*='SKU'], .sku-input"
SKU_CONFIRM_BUTTON = "button:has-text('Рассчитать'), button[type='submit']"

OPTION_SIMILAR_PRODUCTS = "input[type='checkbox'][id*='similar'], label:has-text('Добавить похожие товары')"
OPTION_BEST_IN_CLUSTERS = "input[type='checkbox'][id*='cluster'], label:has-text('Лучшие в кластерах')"

DOWNLOAD_CSV_BUTTON = "button:has-text('Скачать CSV'), button:has-text('Экспорт')"
DOWNLOAD_LINK = "a[href$='.csv'], .download-link"

TABLE_RESULTS = "table, .data-table"
FREQUENCY_COLUMN = "th:has-text('Частота WB'), td:has-text('Частота WB')"
KEYWORD_COLUMN = "th:has-text('Ключевая фраза'), td:has-text('Ключевая фраза')"

LOGIN_FORM = "form[action*='login'], .login-form"
LOGIN_USERNAME = "input[name='username'], input[type='email']"
LOGIN_PASSWORD = "input[name='password'], input[type='password']"
