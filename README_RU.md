# Ozon SEO Автопайплайн 🛒

Автоматический пайплайн для SEO-оптимизации товаров на маркетплейсе Ozon.

## 📋 Что делает этот проект

Пайплайн автоматизирует процесс оптимизации описаний товаров на Ozon:

1. **Сбор конкурентов** - Поиск 3 уникальных продавцов в категории товара
2. **Расширение запросов** - Использование MPSTATS для сбора ключевых слов конкурентов
3. **Фильтрация** - Оставление только высокочастотных запросов (частота WB >= 2000)
4. **Генерация описания** - Создание SEO-оптимизированного описания через OpenRouter AI
5. **Обновление на Ozon** - Загрузка нового описания через Ozon Seller API

## 🚀 Быстрый старт

### Способ 1: Веб-интерфейс (рекомендуется)

1. **Настройка окружения:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Настройка Chrome CDP:**
   - Запустите скрипт `scripts/start_chrome_cdp.bat`
   - Chrome откроется в специальном режиме
   - Войдите в аккаунт на [Ozon.ru](https://www.ozon.ru)
   - Войдите в аккаунт на [MPSTATS.io](https://mpstats.io)

3. **Настройка API ключей:**
   - Скопируйте `.env.example` в `.env`
   - Откройте `.env` и заполните все необходимые поля:
     ```env
     OPENROUTER_API_KEY=ваш_ключ_openrouter
     OZON_CLIENT_ID=ваш_client_id
     OZON_API_KEY=ваш_api_key
     CDP_URL=http://localhost:9222
     DOWNLOAD_DIR=data/tmp
     RUN_HEADLESS=false
     ```

4. **Запуск веб-интерфейса:**
   ```bash
   scripts\start_web_ui.bat
   ```

5. **Использование:**
   - Откроется браузер с веб-интерфейсом по адресу `http://localhost:8501`
   - Загрузите CSV/Excel файл или введите данные вручную
   - Настройте параметры (лимит, загрузка на Ozon)
   - Нажмите "Запустить пайплайн"
   - Следите за прогрессом и логами

### Способ 2: Командная строка (CLI)

1. **Настройка окружения:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Настройка Chrome CDP:**
   ```bash
   scripts\start_chrome_cdp.bat
   ```

3. **Подготовка входного файла:**
   - Создайте CSV или Excel файл с колонками: `ozon_sku`, `name`, `category`
   - Пример:
     ```csv
     ozon_sku,name,category
     123456,iPhone 13,Смартфоны
     789012,Samsung Galaxy S22,Смартфоны
     ```

4. **Запуск пайплайна:**
   ```bash
   # Тестовый запуск без загрузки на Ozon
   python -m src.main --input-file data/in/input.csv --limit 1 --no-upload

   # Полный запуск с загрузкой на Ozon
   python -m src.main --input-file data/in/input.csv --confirm-upload
   ```

## 📁 Структура проекта

```
ozon-seo-pipeline/
├── src/
│   ├── main.py                 # Основной пайплайн (CLI)
│   ├── web_ui.py              # Веб-интерфейс (Streamlit)
│   └── modules/
│       ├── browser.py                    # Управление браузером через CDP
│       ├── input_reader.py               # Чтение CSV/Excel
│       ├── ozon_competitor_collector.py  # Сбор конкурентов на Ozon
│       ├── mpstats_runner.py             # Работа с MPSTATS
│       ├── keyword_filterer.py           # Фильтрация ключевых слов
│       ├── description_generator.py      # Генерация описания через OpenRouter
│       ├── ozon_api_client.py            # Клиент Ozon Seller API
│       └── daily_report.py               # Дневной отчет
├── scripts/
│   ├── start_chrome_cdp.bat    # Запуск Chrome в режиме CDP
│   ├── start_web_ui.bat        # Запуск веб-интерфейса
│   └── convert_seller_csv.py    # Конвертация CSV продавца
├── data/
│   ├── in/                     # Входные файлы
│   ├── out/                    # Выходные артефакты
│   └── tmp/                    # Временные файлы
├── docs/                       # Документация
├── tests/                      # Тесты
├── logs/                       # Логи запусков
├── .env.example                # Шаблон переменных окружения
└── requirements.txt            # Зависимости
```

## 🔧 Требования

- **Python:** 3.11 или выше
- **Chrome:** Любая современная версия
- **Аккаунты:**
  - Seller-аккаунт на Ozon.ru
  - Аккаунт на MPSTATS.io
  - API ключ OpenRouter.ai
  - API ключи Ozon Seller API

## ⚙️ Настройка

### Переменные окружения (.env)

```env
# API ключи
OPENROUTER_API_KEY=sk-or-v1-ваш_ключ
OZON_CLIENT_ID=ваш_client_id
OZON_API_KEY=ваш_api_key

# Настройки браузера
CDP_URL=http://localhost:9222
RUN_HEADLESS=false

# Директории
DOWNLOAD_DIR=data/tmp
```

### Где взять API ключи

#### OpenRouter API Key
1. Зарегистрируйтесь на [OpenRouter.ai](https://openrouter.ai)
2. Создайте API ключ в настройках аккаунта
3. Добавьте ключ в `.env` файл

#### Ozon Seller API Keys
1. Зайдите в [Личный кабинет продавца Ozon](https://seller-edu.ozon.ru/docs/#section/Vvedenie)
2. Перейдите в раздел "API" → "Настройки"
3. Создайте новые ключи (Client ID и API Key)
4. Добавьте ключи в `.env` файл

## 📖 Использование

### Веб-интерфейс

1. Запустите `scripts/start_web_ui.bat`
2. Веб-интерфейс откроется автоматически
3. Загрузите файл или введите данные вручную
4. Настройте параметры:
   - **Лимит:** Количество товаров для обработки
   - **Подтвердить загрузку:** Обновить описания на Ozon (осторожно!)
   - **Пропустить загрузку:** Только подготовка данных
5. Нажмите "Запустить пайплайн"
6. Следите за прогрессом и логами

### Командная строка

```bash
# Показать справку
python -m src.main --help

# Тестовый запуск (1 товар, без загрузки)
python -m src.main --input-file data/in/input.csv --limit 1 --no-upload

# Полный запуск всех товаров
python -m src.main --input-file data/in/input.csv

# Полный запуск с подтверждением загрузки
python -m src.main --input-file data/in/input.csv --confirm-upload

# Запуск с конкретной датой
python -m src.main --input-file data/in/input.csv --date 2026-01-28
```

## 📊 Результаты

Для каждого обрабатываемого товара создается папка:
```
data/out/2026-01-28/123456/
├── competitors_raw.json       # Сырые данные конкурентов
├── mpstats.csv                # Отчет MPSTATS
├── keywords.txt               # Отфильтрованные ключевые слова
├── prompt.txt                 # Промт для генерации
├── description.txt            # Сгенерированное описание
└── debug/                     # Скриншоты при ошибках
```

Дневной отчет сохраняется в:
```
data/out/daily_2026-01-28.xlsx
```

Логи запуска сохраняются в:
```
logs/run_2026-01-28.jsonl
```

## 🐛 Устранение проблем

### Ошибка: Chrome CDP не подключается

**Проблема:** `Connection refused` или `Timeout` при подключении к Chrome

**Решение:**
1. Убедитесь, что `start_chrome_cdp.bat` запущен
2. Проверьте, что Chrome открыт и не заблокирован
3. Перезапустите Chrome через `start_chrome_cdp.bat`
4. Проверьте, что порт 9222 не занят другим приложением

### Ошибка: MPSTATS требует логин

**Проблема:** `MPSTATS_NOT_LOGGED_IN` при попытке использовать MPSTATS

**Решение:**
1. Откройте Chrome (запущенный через CDP)
2. Перейдите на [MPSTATS.io](https://mpstats.io)
3. Войдите в аккаунт
4. Перезапустите пайплайн

### Ошибка: Нет конкурентов

**Проблема:** `NOT_ENOUGH_COMPETITORS` или `OZON_NO_RESULTS`

**Решение:**
1. Проверьте правильность категории товара
2. Попробуйте более общую категорию
3. Убедитесь, что категория существует на Ozon

### Ошибка: Нет ключевых слов

**Проблема:** `NO_KEYWORDS` после фильтрации

**Решение:**
1. Проверьте, что MPSTATS скачал корректный CSV
2. Уменьшите порог частоты (в коде измените `2000` на меньшее значение)
3. Попробуйте другие конкуренты

### Ошибка: Ozon API

**Проблема:** Ошибка при обновлении описания на Ozon

**Решение:**
1. Проверьте правильность API ключей в `.env`
2. Убедитесь, что SKU существует на Ozon
3. Проверьте, что описание соответствует требованиям Ozon (длина 1000-2000 символов)
4. Используйте `--no-upload` для тестирования без изменений

## 📝 Формат входного файла

### CSV формат

Поддерживаются два разделителя: запятая (`,`) и точка с запятой (`;`)

```csv
ozon_sku,name,category
123456,iPhone 13 128GB Black,Смартфоны
789012,Samsung Galaxy S22 256GB,Смартфоны
345678,Xiaomi Redmi Note 11,Смартфоны
```

### Excel формат

То же самое, но в формате Excel (`.xlsx` или `.xls`)

Обязательные колонки:
- `ozon_sku` - SKU товара на Ozon
- `name` - Название товара
- `category` - Категория для поиска конкурентов

## 🧪 Тестирование

```bash
# Запуск всех тестов
pytest tests/ -v

# Запуск конкретного теста
pytest tests/test_unit.py::test_csv_parsing -v

# Запуск с покрытием
pytest tests/ --cov=src --cov-report=html
```

## 📚 Дополнительная документация

- [Формат входного файла](docs/input_format.md)
- [Селекторы Ozon UI](docs/selectors_ozon.md)
- [Селекторы MPSTATS UI](docs/selectors_mpstats.md)
- [Настройка Chrome CDP](docs/chrome_cdp_setup.md)
- [AGENTS.md](AGENTS.md) - Руководство для разработчиков

## 🤝 Поддержка

Если возникли вопросы или проблемы:

1. Проверьте раздел [Устранение проблем](#-устранение-проблем)
2. Посмотрите логи в папке `logs/`
3. Проверьте дневной отчет в `data/out/daily_*.xlsx`
4. Изучите скриншоты в `data/out/<дата>/<sku>/debug/`

## 📄 Лицензия

Проект создан для автоматизации SEO-оптимизации на Ozon.

## 🙏 Благодарности

- [Ozon](https://www.ozon.ru) - Маркетплейс
- [MPSTATS](https://mpstats.io) - Аналитика маркетплейсов
- [OpenRouter](https://openrouter.ai) - API для AI моделей
- [Streamlit](https://streamlit.io) - Фреймворк для веб-интерфейсов
- [Playwright](https://playwright.dev) - Автоматизация браузера
