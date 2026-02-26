# Roadmap — Автопайплайн: Ozon (конкуренты) → MPSTATS → OpenRouter → Ozon (описание)

## Этап 0: Настройка opencode + MCP (поиск по вебу и UI-разведка)

### [x] 0.1 Зафиксировать, какие MCP доступны в opencode

- [x] В корне проекта создать `docs/mcp_inventory.md` и перечислить (1 строка на инструмент): DuckDuckGo MCP (поиск+fetch), Playwright MCP (браузер), и любые другие доступные MCP.
Acceptance: В файле есть список MCP/инструментов и кратко “для чего нужен каждый”.
- [x] Добавить в `AGENTS.md` правило: “Для любой интеграции/эндпоинта сначала использовать DDG MCP, чтобы найти официальную документацию, затем сохранить ссылку в docs”.
Acceptance: В `AGENTS.md` есть отдельный раздел “Web research via DDG MCP”.
- [x] Добавить в `AGENTS.md` правило: “Для селекторов Ozon/MPSTATS использовать Playwright MCP для исследования DOM и стабилизации селекторов, затем сохранять в `docs/selectors_*.md`”.
Acceptance: В `AGENTS.md` есть отдельный раздел “Selectors via Playwright MCP”.


### [x] 0.2 DDG MCP: шаблон исследования документации

- [x] В `docs/research_playbook.md` описать стандартный 3‑шаговый протокол: DDG search → открыть 1–3 топ‑URL → DDG fetch_content → выписать конкретные поля/эндпоинты/ограничения.
Acceptance: В документе есть чеклист и пример записи результата.
- [x] Добавить “белый список” доменов для приоритета: `docs.ozon.ru`, `wiki.mpstats.io`, `mpstats.io`.
Acceptance: В `docs/research_playbook.md` перечислены домены и правило приоритета.
- [x] Зафиксировать в `docs/research_sources.md` ссылки на документацию: Ozon Seller API “How to Work with API” и страницу про MCP servers в OpenCode.[^1][^2]
Acceptance: В файле есть 2 ссылки и 1–2 строки, что именно на них ищем.[^2][^1]


### [x] 0.3 Мини-демо: Playwright CDP подключение (без логики проекта)

- [x] Создать `scripts/start_chrome_cdp.bat` для запуска Chrome с `--remote-debugging-port=9222` и отдельным профилем автоматизации.
Acceptance: После запуска `.bat` Chrome открывается и остаётся запущенным.
- [x] Создать `src/demo_connect_cdp.py`: подключиться к открытому Chrome через `connect_over_cdp`, открыть новую вкладку и перейти на `https://www.ozon.ru`.
Acceptance: Скрипт открывает вкладку Ozon через уже запущенный Chrome и не требует логина; код использует `connect_over_cdp` как в доках Playwright.
- [x] Добавить задачу “проверка логина”: в демо открыть `mpstats.io` и сделать скриншот `data/out/screenshots/mpstats_logged_in.png`.
Acceptance: Скриншот создаётся, на нём видно, что пользователь залогинен (нет формы логина).


## Этап 1: Каркас проекта (одна программа, 1 кнопка)

### [x] 1.1 Структура репозитория и зависимости

- [x] Создать папки: `src/`, `data/in/`, `data/out/`, `data/tmp/`, `data/out/screenshots/`, `logs/`, `docs/`.
Acceptance: Папки существуют; “пустой” запуск не падает из‑за отсутствующих директорий.
- [x] Создать `requirements.txt` (playwright, pandas, openpyxl, python-dotenv, requests).
Acceptance: `pip install -r requirements.txt` завершается без ошибок.
- [x] Добавить `README_run.md` с 3 шагами: (1) запустить `start_chrome_cdp.bat`, (2) залогиниться в Ozon и MPSTATS, (3) запустить `python -m src.main --input-xlsx ...`.
Acceptance: README содержит ровно один “основной” сценарий запуска и путь к входному Excel.


### [x] 1.2 Конфигурация и секреты

- [x] Добавить `.env.example`: `OPENROUTER_API_KEY`, `OZON_CLIENT_ID`, `OZON_API_KEY`, `CDP_URL=http://localhost:9222`, `DOWNLOAD_DIR`, `RUN_HEADLESS=false`.
Acceptance: `.env.example` содержит все переменные, необходимые для запуска.
- [x] Реализовать загрузку `.env` и обязательную валидацию секретов при старте.
Acceptance: При отсутствии ключей процесс завершается с понятной ошибкой и кодом возврата ≠ 0.
- [ ] Реализовать маскирование секретов в логах (не печатать ключи целиком).
Acceptance: В логах не встречаются значения из `.env`.


### [x] 1.3 CLI “одна кнопка”

- [x] Создать `src/main.py` с аргументами: `--input-xlsx`, `--date`, `--limit`, `--confirm-upload`, `--no-upload`.
Acceptance: `python -m src.main --help` выводит подсказку; `--no-upload` работает без обращения к Ozon API.
- [x] Добавить единый JSONL-лог `logs/run_<date>.jsonl` (поля: `run_id`, `ozon_sku`, `step`, `status`, `duration_ms`, `error`).
Acceptance: После запуска создаётся файл, и в нём есть минимум 10 событий на 1 SKU.
- [x] Добавить “артефакты по SKU” (всё складывать в `data/out/<date>/<ozon_sku>/...`).
Acceptance: Для 1 SKU создаётся папка и в неё пишутся файлы.


## Этап 2: Входной Excel + дневной отчёт “что сделал за сутки”

### [x] 2.1 Формат входного Excel

- [x] Зафиксировать формат `data/in/input.xlsx` с колонками: `ozon_sku`, `name`, `category`.
Acceptance: В `docs/input_format.md` есть описание колонок и пример одной строки.
- [x] Реализовать чтение Excel и строгую валидацию (колонки обязательны, значения не пустые).
Acceptance: При ошибке валидации выводится список проблемных строк (индексы) и причина.
- [x] Сохранить подготовленные данные in `data/out/prepared_<date>.csv`.
Acceptance: CSV создан и содержит нормализованные строки.


### [x] 2.2 Дневной Excel-лог (вариант A)

- [x] Создать `data/out/daily_<date>.xlsx` с колонками: `ozon_sku`, `name`, `category`, `status`, `started_at`, `finished_at`, `competitor_skus`, `competitor_sellers`, `mpstats_csv_path`, `keywords_count`, `description_path`, `ozon_api_status`, `error`.
Acceptance: Файл создаётся при старте и открывается в Excel.
- [x] Реализовать инкрементальное обновление дневного отчёта после каждого крупного шага (с сохранением на диск).
Acceptance: При аварийной остановке прогресс уже обработанных SKU не теряется.
- [x] Реализовать “skip OK”: если в текущем `daily_<date>.xlsx` для SKU уже `status=OK`, то пропускать SKU.
Acceptance: Повторный запуск в тот же день не обрабатывает уже успешные SKU.


## Этап 3: Подключение к открытому Chrome (CDP) и общая инфраструктура UI-бота

### [x] 3.1 BrowserManager через CDP

- [x] Реализовать `BrowserManager.connect()` → `playwright.chromium.connect_over_cdp(CDP_URL)` и выбор `default_context = browser.contexts[^0]`.
Acceptance: При запущенном Chrome с CDP подключение стабильно работает 3 раза подряд.
- [x] Реализовать получение `page`: использовать существующую вкладку или создать новую.
Acceptance: Всегда получается объект `page`, и `page.goto("https://www.ozon.ru")` отрабатывает.
- [x] Добавить “скриншот на ошибке” и сохранение текущего URL.
Acceptance: При исключении создаётся PNG и в логе записан URL.


### [x] 3.2 Playwright MCP: разведка селекторов как обязательный шаг разработки

- [x] Создать `docs/selectors_ozon.md` и `docs/selectors_mpstats.md` со схемой: “Элемент → 2–3 селектора → примечания/фоллбеки”.
Acceptance: В каждом файле есть минимум 5 элементов, даже если часть пока TBD.
- [x] Добавить в `src/selectors_ozon.py` и `src/selectors_mpstats.py` константы селекторов (без логики).
Acceptance: В коде бизнес-логики нет “сырых” CSS/XPath, всё импортируется из selectors-файлов.
- [ ] Ввести правило: перед фиксацией селектора агент проверяет его через Playwright MCP на реальной странице и сохраняет подтверждение (скрин/комментарий).
Acceptance: У каждого селектора в docs есть пометка “verified” и дата проверки.


## [x] Этап 4: Ozon UI — сбор 3 конкурентов (первые 3 товара разных продавцов)

### [x] 4.1 Поиск по category и сбор кандидатов

- [x] Реализовать `OzonCompetitorCollector.search(category)` → открыть Ozon, ввести `category`, дождаться выдачи.
Acceptance: Для популярной категории найдено ≥ 10 результатов или выставлен статус `OZON_NO_RESULTS`.
- [x] Собрать первые N кандидатов (например 30) как URL карточек обычных товаров.
Acceptance: В `data/tmp/ozon_candidates_<our_sku>.json` сохранён список URL.
- [x] Добавить пропуск не‑карточек (реклама/витрина/категория) по признакам URL/DOM.
Acceptance: В финальном списке кандидатов отсутствуют URL, не ведущие на карточку товара.


### [x] 4.2 Извлечение seller_name и Ozon SKU конкурента из карточки

- [x] Реализовать переход в карточку кандидата и извлечение `seller_name` (строка, trim, сравнение case-insensitive).
Acceptance: Для 5 подряд карточек получается непустой `seller_name` или корректный статус `OZON_SELLER_NOT_FOUND`.
- [x] Реализовать извлечение Ozon SKU конкурента из UI карточки (как вы требуете — именно из UI).
Acceptance: Для 5 подряд карточек извлекается `competitor_ozon_sku` или фиксируется `OZON_SKU_NOT_FOUND` со скриншотом.
- [x] Сохранить `competitors_raw.json` со всеми попытками (url, seller_name, competitor_ozon_sku, status).
Acceptance: JSON содержит историю прохода по кандидатам и причины пропусков.


### [x] 4.3 Отбор первых 3 разных продавцов

- [x] Реализовать отбор: идти по кандидатам сверху вниз, собирать первые 3 записи с уникальным `seller_name`.
Acceptance: В результате ровно 3 конкурента и 3 уникальных seller_name.
- [x] Если 3 уникальных продавца не набрались за N кандидатов — выставить `status=NOT_ENOUGH_COMPETITORS`.
Acceptance: SKU помечен статусом, и пайплайн переходит к следующему SKU.
- [x] Записать в дневной отчёт `competitor_skus` и `competitor_sellers` как CSV-строки.
Acceptance: В `daily_<date>.xlsx` заполнены обе колонки.


## [x] Этап 5: MPSTATS UI — расширение запросов → похожие товары → лучшие в кластерах → CSV

### [x] 5.1 Навигация в MPSTATS (через UI)

- [ ] Реализовать `MpstatsRunner.open_query_expansion()` через клики: меню → SEO → Расширение запросов.
Acceptance: Открыта нужная страница и доступно поле для вставки SKU.
- [ ] Добавить проверку логина (если видим логин-экран — статус `MPSTATS_NOT_LOGGED_IN`).
Acceptance: При разлогине создаётся скриншот и понятная ошибка в Excel.
- [ ] Добавить устойчивые ожидания элементов (locator wait) вместо `sleep`.
Acceptance: 3 запуска подряд доходят до состояния “можно вставлять SKU”.


### [x] 5.2 Вставка 3 Ozon SKU конкурентов и запуск опций

- [ ] Вставить 3 `competitor_ozon_sku` (по одному на строку) и подтвердить.
Acceptance: UI принимает все 3 SKU без ошибок валидации.
- [ ] Включить “Добавить похожие товары”.
Acceptance: Переключатель включён перед построением результата.
- [ ] Включить “Лучшие в кластерах”.
Acceptance: Переключатель включён, а результат обновлён/перестроен.


### [x] 5.3 Скачивание CSV (download flow)

- [ ] Реализовать скачивание CSV через Playwright download-ожидание и сохранение файла.
Acceptance: CSV сохранён в `data/out/<date>/<our_sku>/mpstats.csv` и размер файла > 0.
- [ ] Записать путь `mpstats_csv_path` в дневной Excel.
Acceptance: В `daily_<date>.xlsx` заполнена колонка `mpstats_csv_path`.
- [ ] Добавить артефакт: скриншот экрана перед скачиванием `mpstats_before_download.png`.
Acceptance: Скриншот создаётся для каждого SKU, дошедшего до шага скачивания.


## [x] Этап 6: Фильтрация отчёта (Частота WB ≥ 2000) и экспорт ключей

### [x] 6.1 Парсинг CSV и нормализация “Частота WB”

- [ ] Прочитать CSV в DataFrame (с авто-детектом разделителя/кодировки при необходимости).
Acceptance: DataFrame загружается без исключений или выставляется `MPSTATS_CSV_READ_FAIL` с сохранением файла.
- [ ] Проверить наличие колонки `Частота WB`.
Acceptance: При отсутствии — `status=MPSTATS_BAD_FORMAT`, `error` заполнен.
- [ ] Привести `Частота WB` к числу; пустые/текстовые значения считать 0.
Acceptance: Колонка числовая, NaN отсутствуют (заменены на 0).


### [x] 6.2 Фильтр и ключи

- [ ] Отфильтровать строки, где `Частота WB` < 2000.
Acceptance: В итоговом наборе нет строк с `Частота WB` < 2000.
- [ ] Собрать все ключевые фразы после фильтра (без ограничения количества), с дедупликацией точных дублей.
Acceptance: В `keywords.txt` нет точных дублей строк.
- [ ] Сохранить `data/out/<date>/<our_sku>/keywords.txt` и записать `keywords_count`.
Acceptance: `keywords_count` в Excel равен числу строк `keywords.txt`.


### [x] 6.3 Пустой результат

- [ ] Если ключей нет — выставить `status=NO_KEYWORDS` и пропустить генерацию/загрузку.
Acceptance: Для SKU со статусом `NO_KEYWORDS` отсутствуют файлы `prompt.txt`/`description.txt`.


## [x] Этап 7: OpenRouter — генерация SEO-описания (1 вариант)

### [x] 7.1 Сбор промта

- [ ] Сгенерировать промт по вашему шаблону: подставить `name` и список ключей в “Ключевые слова: ( ... )”.
Acceptance: Создан `data/out/<date>/<our_sku>/prompt.txt`, содержит название товара и ключи.
- [ ] Добавить пост‑проверку длины результата: 1000–2000 знаков без пробелов.
Acceptance: При выходе за диапазон выставляется `status=DESCRIPTION_LENGTH_FAIL`.
- [ ] Добавить пост‑проверку “не добавлять того, чего нет в названии” как эвристический чек (минимум: список запрещённых терминов проекта).
Acceptance: При срабатывании чекера выставляется `status=DESCRIPTION_POLICY_FAIL` и сохраняется причина.


### [x] 7.2 Вызов OpenRouter API

- [ ] Реализовать вызов OpenRouter с моделью `deepseek/deepseek-r1-0528:free`, с таймаутами и 3 ретраями на 429/5xx.
Acceptance: На 1 тестовом SKU стабильно получается непустой текст.
- [ ] Сохранить описание в `data/out/<date>/<our_sku>/description.txt`.
Acceptance: Файл существует и содержит текст.
- [ ] Записать `description_path` в дневной Excel.
Acceptance: В `daily_<date>.xlsx` заполнена колонка `description_path`.


## [x] Этап 8: Ozon Seller API — обновление description для нашего SKU (из входного Excel)

### [x] 8.1 DDG MCP: найти точные методы обновления описания

- [ ] Через DDG MCP найти официальные страницы Ozon Seller API по теме “update product description / edit product / update attributes”.
Acceptance: В `docs/ozon_api_mapping.md` сохранены 2–5 релевантных ссылок (URL) и короткие заметки по каждой.[^1]
- [ ] Через DDG MCP открыть эти URL и выписать: какой идентификатор нужен (product_id/offer_id/sku), какой endpoint, какой JSON payload.
Acceptance: В `docs/ozon_api_mapping.md` есть конкретные поля запроса и пример тела запроса (без секретов).[^1]
- [ ] Зафиксировать решение маппинга: “наш SKU из Excel” → “ID для API” (если нужен промежуточный метод получения ID — описать его).
Acceptance: В документе есть пошаговый алгоритм маппинга и он не содержит “магии/догадок”.


### [x] 8.2 Реализация Ozon API клиента и маппинга

- [ ] Реализовать `OzonClient` (requests, headers с Client-Id и Api-Key, таймауты, ретраи).
Acceptance: Клиент делает тестовый запрос (например “ping/list/lookup”) и получает JSON или понятную ошибку.
- [ ] Реализовать функцию `resolve_target_id_from_sku(ozon_sku)` согласно `docs/ozon_api_mapping.md`.
Acceptance: Для 1 SKU функция возвращает целевой ID или статус `OZON_ID_RESOLVE_FAIL`.
- [ ] Реализовать `update_description(target_id, description_text)` строго “только описание” (не трогать другие поля).
Acceptance: Метод возвращает `OK`/`ERROR` и пишет детали в JSONL-лог.


### [x] 8.3 Безопасность заливки

- [ ] По умолчанию запретить обновление; разрешать только при `--confirm-upload` (иначе — режим подготовки).
Acceptance: Без `--confirm-upload` сетевых запросов на изменение товара нет.
- [ ] Реализовать `--no-upload`, который всегда пропускает API-обновление.
Acceptance: При `--no-upload` `ozon_api_status` остаётся пустым, а статус отражает “готово к заливке”.
- [ ] Записывать `ozon_api_status` в дневной Excel (OK / код ошибки / сообщение).
Acceptance: После попытки обновления колонка заполнена для каждого SKU, дошедшего до шага.


## [x] Этап 9: Сквозной прогон и стабилизация

### [x] 9.1 Сквозной прогон на 1 SKU (без заливки)

- [ ] Запустить `--limit=1 --no-upload` и пройти путь: Ozon конкуренты → MPSTATS CSV → фильтр → OpenRouter.
Acceptance: В `data/out/<date>/<our_sku>/` есть `competitors.json`, `mpstats.csv`, `keywords.txt`, `prompt.txt`, `description.txt`.
- [ ] Добавить итоговый статус на SKU: `OK_READY_TO_UPLOAD` (если всё готово, но `--no-upload`).
Acceptance: В дневном Excel для SKU статус `OK_READY_TO_UPLOAD`.
- [ ] Добавить “сводку” в конце запуска (OK/ошибки/основные причины).
Acceptance: В логе есть финальное событие `run_summary`.


### [x] 9.2 Стабилизация UI-шагов через Playwright MCP

- [ ] Для Ozon: через Playwright MCP проверить устойчивость селекторов seller/SKU на 10 карточках из разных категорий и обновить `docs/selectors_ozon.md`.
Acceptance: В `docs/selectors_ozon.md` есть заметки по вариативности карточек и фоллбеки.
- [ ] Для MPSTATS: через Playwright MCP уточнить селекторы меню/SEO/Расширение запросов/Скачать CSV и обновить `docs/selectors_mpstats.md`.
Acceptance: В `docs/selectors_mpstats.md` есть фоллбек-цепочки и отметка “verified”.
- [ ] Добавить защиту от всплывашек/баннеров: общий хук “закрыть попап, если найден”.
Acceptance: При появлении попапа шаг не ломается и продолжает выполнение.


## Risks \& Spikes

- [ ] Спайк: Ozon UI — где именно всегда доступен SKU конкурента (из UI) и как пережить разные шаблоны карточек.
Acceptance: В `docs/ozon_sku_in_ui.md` описаны 2–3 способа извлечения и критерий выбора.
- [ ] Спайк: MPSTATS UI может менять верстку; нужен план обслуживания селекторов.
Acceptance: В `docs/mpstats_maintenance.md` описан регламент обновления селекторов и диагностики.
- [ ] Спайк: лимиты/ошибки OpenRouter free-модели и политика деградации (skip/retry/stop-run).
Acceptance: В `docs/openrouter_limits.md` зафиксированы коды ошибок и поведение пайплайна.
- [ ] Спайк: Ozon Seller API — подтвердить точный endpoint и требуемый ID для обновления description через DDG MCP и официальные страницы.[^1]
Acceptance: В `docs/ozon_api_mapping.md` есть проверенный пример запроса и ожидаемый ответ.[^1]


## Testing Strategy

- [x] Unit-тесты (без браузера): чтение Excel, фильтр , дедуп ключей, проверка длины описания.
Acceptance: `pytest` проходит локально и покрывает минимум 6 функций.
- [ ] Интеграционный “smoke” тест: `--limit=1 --no-upload` (с реальным Chrome CDP).
Acceptance: Тест создаёт все артефакты и ставит предсказуемый статус в Excel.
- [x] Набор фикстур CSV MPSTATS в `tests/fixtures/` (минимум: нормальный, без `Частота WB`, пустой).
Acceptance: Для каждой фикстуры ожидаемый статус/результат проверяется assert-ами.


## Observability / Logging

- [x] Ввести `run_id` и логировать длительность каждого шага (Ozon search, Ozon parse, MPSTATS build, MPSTATS download, filter, OpenRouter, Ozon API).
Acceptance: В JSONL логе для каждого шага есть `duration_ms`.
- [x] Логировать счётчики: `ozon_candidates_count`, `unique_sellers_found`, `keywords_count`.
Acceptance: Значения присутствуют в логе и согласуются с артефактами.

```
- [x] На любую ошибку сохранять: скриншот, URL, html snapshot (если возможно) в `data/out/<date>/<sku>/debug/`.
```

Acceptance: При искусственной ошибке всегда есть минимум 1 скриншот и запись ошибки в Excel.

## Definition of Done

- [x] Одна программа принимает `data/in/input.xlsx` (колонки `ozon_sku/name/category`) и по запуску делает всё: подключается к открытому Chrome (CDP) → собирает 3 конкурента разных продавцов на Ozon → строит/скачивает CSV в MPSTATS → фильтрует `Частота WB >= 2000` → генерирует 1 SEO-описание → (опционально) обновляет description через Ozon Seller API.
Acceptance: На 3 строках входного Excel минимум 1 SKU получает `OK` или `OK_READY_TO_UPLOAD`, остальные имеют корректные статусы и заполненный `error`.
- [x] Дневной отчёт `data/out/daily_<date>.xlsx` содержит список SKU за сутки и трейс прогресса по каждому.
Acceptance: В отчёте заполнены пути к артефактам и финальные статусы по всем строкам.
- [x] Исследование документации и селекторов формализовано: агент использует DDG MCP для ссылок/эндпоинтов и Playwright MCP для проверки селекторов, фиксируя результаты в `docs/`.
Acceptance: В `docs/` есть актуальные `ozon_api_mapping.md`, `selectors_ozon.md`, `selectors_mpstats.md` с проверенными данными.