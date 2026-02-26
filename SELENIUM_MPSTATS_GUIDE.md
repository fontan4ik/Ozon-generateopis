# Selenium MPStats Automation Guide

## 🚀 Быстрый старт

### 1. Запуск Chrome CDP
Откройте файл `scripts/start_chrome_cdp.bat` - это запустит Chrome в режиме автоматизации.

**Важно:** Держите это окно открытым во время работы скриптов!

### 2. Войдите в сервисы (если требуется)
- Откройте в Chrome новую вкладку
- Войдите на https://www.ozon.ru
- Войдите на https://mpstats.io

### 3. Запуск автоматизации

```bash
python -m src.simple_orchestrator --search-url <URL_поиска_Ozon>
```

Пример:
```bash
python -m src.simple_orchestrator --search-url "https://www.ozon.ru/search/?text=телефон"
```

### 4. Или без параметров (использует текущую страницу Chrome):
```bash
python -m src.simple_orchestrator
```

## ⚙️ Параметры

| Параметр | Описание | По умолчанию |
|----------|----------|----------------|
| `--search-url` | URL поиска Ozon | Использовать текущую страницу |
| `--max-sellers` | Макс. количество уникальных продавцов | 3 |
| `--output-dir` | Директория для сохранения файлов | `c:\AI\Work1` |
| `--cdp-url` | Chrome CDP URL | `http://localhost:9222` |

## 📋 Что делает скрипт

### Шаг 1: Поиск уникальных продавцов Ozon
1. Переходит на страницу поиска Ozon
2. Извлекает товары из результатов
3. Для каждого товара:
   - Открывает страницу товара
   - Извлекает SKU продавца
   - Сохраняет информацию о продавце
4. Останавливается когда найдёт N уникальных продавцов (по умолчанию 3)

### Шаг 2: Анализ MPStats
1. Переходит на https://mpstats.io/seo/keywords/expanding
2. Выбирает платформу **Ozon**
3. Вводит SKU найденных продавцов
4. Активирует "Добавить похожие товары"
5. Нажимает "Подобрать запросы"
6. Ждёт обработки (20 секунд)
7. Активирует "Лучшие в кластерах"
8. Нажимает "Скачать" (первая кнопка)
9. Нажимает "Скачать" (вторая кнопка в попапе)
10. Скачивает Excel файл
11. Копирует файл в рабочую директорию с таймштампом

## 📁 Результаты работы

### Создаются файлы:
- `unique_sellers.json` - информация о найденных продавцах
- `mpstats_expansion_YYYYMMDD_HHMMSS.xlsx` - скачанный отчёт MPStats

### Пример `unique_sellers.json`:
```json
[
  {
    "url": "https://www.ozon.ru/product/...",
    "name": "WOLTA",
    "seller_id": "245028",
    "sku": "1649892562"
  },
  {
    "url": "https://www.ozon.ru/product/...",
    "name": "ЭРА",
    "seller_id": "1994030",
    "sku": "840964790"
  }
]
```

## 🔧 Модульная структура

### Файлы проекта:
- **`src/simple_orchestrator.py`** - главный оркестратор (точка входа)
- **`src/modules/mpstats_selenium.py`** - модуль MPStats автоматизации
- **`src/modules/browser.py`** - управление браузером (существует)

### Существующие модули:
- `src/modules/ozon_competitor_collector.py` - сбор конкурентов (Ozon API)
- `src/modules/mpstats_runner.py` - MPStats автоматизация (API версия)
- `src/modules/browser_selenium.py` - Selenium адаптер

## 🆕 Различия версий MPStats автоматизации

### Selenium версия (новая):
- ✅ Использует Chrome CDP
- ✅ Простой и надёжный
- ✅ Работает через UI (как пользователь)
- ✅ Не требует API ключей
- ❌ Медленнее (эмуляция действий пользователя)

### API версия (существующая):
- ✅ Быстрее (прямые API вызовы)
- ❌ Требует API ключи MPStats
- ❌ Сложнее в отладке
- ⚠️ Могут меняться эндпоинты API

## 🎯 Когда использовать Selenium версию

1. **Когда нужны точные UI действия** (например, "Лучшие в кластерах")
2. **Когда нет API ключей MPStats**
3. **Когда API версия не работает** (меняются эндпоинты)
4. **Для тестирования и разработки**

## 🐛 Решение проблем

### Chrome не подключается
```bash
# Перезапустите scripts/start_chrome_cdp.bat
# Убедитесь, что порт 9222 свободен
```

### Не находятся продавцы
```bash
# Проверьте что вы на странице поиска Ozon
# Убедитесь что товары отображаются
# Попробуйте указать --search-url явно
```

### Не нажимаются кнопки
```bash
# Убедитесь что Chrome запущен с CDP
# Проверьте что вы вошли в mpstats.io
# Попробуйте увеличить время ожидания
```

### Файл не скачивается
```bash
# Проверьте папку Загрузки (Downloads)
# Убедитесь что нет блокировок скачивания в Chrome
# Попробуйте нажать кнопку вручную в Chrome
```

## 📊 Примеры использования

### Пример 1: Автоматический поиск с текущей страницы
```bash
# 1. Запустите start_chrome_cdp.bat
# 2. В Chrome откройте поиск Ozon и найдите товары
# 3. Запустите:
python -m src.simple_orchestrator
```

### Пример 2: Явный URL поиска
```bash
python -m src.simple_orchestrator --search-url "https://www.ozon.ru/search/?text=наушники"
```

### Пример 3: Другое количество продавцов
```bash
python -m src.simple_orchestrator --max-sellers 5
```

## 🔗 Связь с существующим проектом

### Интеграция с основным пайплайном:
```bash
# Основной pipeline (существует):
python -m src.main --input-file data/in/input.xlsx --no-upload

# Новый Selenium режим:
python -m src.simple_orchestrator --search-url <url>
```

### Использование обоих подходов:
1. **Основной pipeline**: Полная автоматизация с API
2. **Selenium режим**: Быстрый анализ через UI

## 📝 Логирование

Все действия логируются в консоль с префиксами:
- `[SELLER]` - операции поиска продавцов
- `[MPStats]` - операции MPStats
- `[*]` - информационные сообщения
- `[OK]` - успешные операции
- `[WARNING]` - предупреждения
- `[ERROR]` - ошибки

## 🎨 Рекомендации

### Для ежедневного использования:
1. Создайте ярлыки на рабочем столе:
   - `start_chrome_cdp.bat` - запуск Chrome CDP
   - Запуск批处理文件 с командой

### Для массовой обработки:
```bash
# Создайте список URL searches
urls.txt
https://www.ozon.ru/search/?text=категория1
https://www.ozon.ru/search/?text=категория2

# Запустите для каждого URL
for url in $(cat urls.txt); do
    python -m src.simple_orchestrator --search-url "$url"
done
```

### Для интеграции в ваш код:
```python
from src.simple_orchestrator import find_unique_sellers
from src.modules.mpstats_selenium import MpstatsSeleniumAutomation
from src.modules.browser import BrowserManager

async def my_workflow():
    browser_manager = BrowserManager()
    await browser_manager.connect()
    driver = await browser_manager.get_driver()

    # Find sellers
    sellers = find_unique_sellers(driver, search_url="...")
    skus = [s['sku'] for s in sellers]

    # Run MPStats
    output_dir = Path("results")
    mpstats = MpstatsSeleniumAutomation(browser_manager, output_dir)
    await mpstats.connect()

    result = await mpstats.run_analysis(skus)
```
