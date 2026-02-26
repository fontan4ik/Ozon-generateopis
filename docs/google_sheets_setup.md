# Google Sheets Integration Setup

This guide explains how to set up Google Sheets integration for tracking pipeline progress.

## Overview

The Ozon automation pipeline can now track progress in Google Sheets instead of (or in addition to) local Excel files. This allows real-time monitoring from any device.

## Prerequisites

- Google Account
- Python 3.11+

## Step-by-Step Setup

### 1. Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Note your Project ID (you'll need it later)

### 2. Enable Google Sheets API

1. In the Google Cloud Console, go to **APIs & Services** > **Library**
2. Search for "Google Sheets API"
3. Click on it and press **Enable**

### 3. Create Service Account

1. Go to **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **Service Account**
3. Fill in the details:
   - Name: `ozon-pipeline` (or any name you prefer)
   - Description: `Service account for Ozon SEO pipeline`
4. Click **Create and Continue**

### 4. Create and Download Credentials

1. After creating the service account, click on it
2. Go to **Keys** tab
3. Click **Add Key** > **Create New Key**
4. Select **JSON** format
5. Click **Create** - the JSON file will download automatically
6. **Important:** Rename this file to `google_credentials.json`
7. Move it to `data/google_credentials.json` in your project directory
8. **Never commit this file to Git!** It contains sensitive credentials

### 5. Create Google Spreadsheet

1. Go to [Google Sheets](https://sheets.google.com/)
2. Create a new spreadsheet
3. Name it (e.g., "Ozon Pipeline Progress")
4. **Get the Spreadsheet ID:**
   - The URL looks like: `https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit`
   - Copy the `SPREADSHEET_ID` part (the long string between `/d/` and `/edit`)

### 6. Share Spreadsheet with Service Account

1. Open the `google_credentials.json` file you downloaded
2. Find the `client_email` field (looks like `ozon-pipeline@project-id.iam.gserviceaccount.com`)
3. Go back to your Google Spreadsheet
4. Click **Share** button
5. Paste the service account email
6. Give it **Editor** permissions
7. Click **Send**

### 7. Configure Environment Variables

Add the following to your `.env` file:

```bash
# Google Sheets API
GOOGLE_CREDENTIALS_PATH=data/google_credentials.json
GOOGLE_SPREADSHEET_ID=your_spreadsheet_id_here
GOOGLE_WORKSHEET_NAME=Sheet1
```

Replace `your_spreadsheet_id_here` with the ID you copied in step 5.

### 8. Install Dependencies

```bash
pip install gspread>=6.1.2 google-auth>=2.25.0
```

Or update from requirements.txt:
```bash
pip install -r requirements.txt
```

### 9. Test the Connection

Run the pipeline with `--limit 1` to test:

```bash
python -m src.main --input-file data/in/input.xlsx --limit 1 --no-upload
```

If successful, you should see:
- `Google Sheets connected: Sheet1 + Completed` in the console
- A new row in your Google Spreadsheet with the SKU data
- A "Completed" worksheet created automatically

## Google Sheet Structure

The pipeline automatically creates **two worksheets**:

### 1. Main Worksheet (default: "Sheet1")

All SKUs with full tracking information:

| Column | Description |
|--------|-------------|
| sku | Ozon SKU |
| name | Product name |
| category | Product category/type |
| status | Processing status (IN_PROGRESS, OK, ERROR_*, etc.) |
| started_at | ISO timestamp when processing started |
| finished_at | ISO timestamp when processing finished |
| has_description | "Да" if description was generated |
| competitor_skus | Comma-separated list of competitor SKUs |
| competitor_sellers | Comma-separated list of competitor names |
| keywords_count | Number of keywords used |
| error | Error message (if any) |

### 2. Completed Worksheet

**Only SKUs with generated descriptions!** This is perfect for:
- Quick filtering of ready-to-upload items
- Export to other systems
- Progress monitoring

| Column | Description |
|--------|-------------|
| sku | Ozon SKU |
| name | Product name |
| category | Product category/type |
| completed_at | ISO timestamp when description was generated |
| keywords_count | Number of keywords used |
| competitor_skus | Comma-separated list of competitor SKUs |

## Sync Modes

The Completed worksheet can be updated in two ways:

### Real-time Mode (Default)

Completed SKUs are added to the "Completed" worksheet **immediately** when their description is generated.

```bash
# This is the default behavior
python -m src.main --input-file data/in/input.xlsx
```

**Pros:**
- See progress in real-time
- Multiple runs don't duplicate entries
- Can monitor while pipeline is running

**Cons:**
- More API calls during execution
- Slightly slower (negligible impact)

### End-of-Pipeline Mode

Completed SKUs are synced **once at the end** of the pipeline run.

```bash
# Use --sync-completed-end flag
python -m src.main --input-file data/in/input.xlsx --sync-completed-end
```

**Pros:**
- Fewer API calls during execution
- Better for very large batches

**Cons:**
- Can't see completed items until pipeline finishes
- Multiple runs may create duplicate entries (automatically deduplicated)

## Using the Completed List

After the pipeline completes, you'll see output like:

```
==================================================
Completed SKUs in Google Sheets: 15
==================================================
  ✓ 1004855876
  ✓ 1004855877
  ✓ 1004855878
  ...

✓ Progress tracked in Google Sheets
  - Main sheet: All SKUs with status
  - Completed sheet: Ready SKUs (15)
```

## Troubleshooting

### Error: `SpreadsheetNotFound`

- Check that `GOOGLE_SPREADSHEET_ID` is correct
- Ensure the service account email has Editor permissions

### Error: `APIError: 403` or `Insufficient permissions`

- Make sure you shared the spreadsheet with the service account email
- Verify the service account has Editor permissions (not Viewer)

### Error: `File not found: google_credentials.json`

- Check that `GOOGLE_CREDENTIALS_PATH` is correct
- Ensure the file exists at the specified path

### Error: `Failed to initialize Google Sheets`

- Check that the credentials file is valid JSON
- Verify the Google Sheets API is enabled in your Google Cloud project

### No data appearing in Google Sheets

- Check the console output for error messages
- If credentials are missing, the pipeline will continue without Google Sheets
- Verify the spreadsheet ID and permissions

## Security Best Practices

1. **Never commit `google_credentials.json` to Git**
2. Add `data/google_credentials.json` to your `.gitignore`
3. Keep the credentials file in a secure location
4. Rotate credentials periodically if needed
5. Use separate service accounts for different environments

## Optional: Disable Google Sheets

If you don't want to use Google Sheets, simply omit the `GOOGLE_SPREADSHEET_ID` from your `.env` file or leave it empty. The pipeline will continue to work normally without Google Sheets integration.

## Advanced Features

### Multiple Worksheets

You can use different worksheets for different environments or dates:

```bash
# Development
GOOGLE_WORKSHEET_NAME=dev

# Production
GOOGLE_WORKSHEET_NAME=prod

# By date (you'll need to create the worksheet manually)
GOOGLE_WORKSHEET_NAME=2026-02-03
```

### Batch Updates

The pipeline buffers updates and sends them in batches of 10 to minimize API calls and avoid rate limits. The buffer is automatically flushed at the end of the run.

### Rate Limits

Google Sheets API has rate limits:
- 100 requests per 100 seconds per user
- 300 requests per 60 seconds per project

The pipeline's buffering mechanism helps stay within these limits. If you encounter rate limit errors, the pipeline will log them but continue processing.

## Support

For issues with:
- **Pipeline integration:** Check the console logs for error messages
- **Google Cloud setup:** See [Google Cloud Documentation](https://cloud.google.com/docs)
- **Google Sheets API:** See [Google Sheets API Documentation](https://developers.google.com/sheets/api)






# Настройка интеграции с Google Sheets

В этом руководстве объясняется, как настроить интеграцию с Google Sheets для отслеживания хода выполнения конвейера.

## Обзор

Теперь автоматизированный конвейер Ozon может отслеживать ход выполнения в Google Sheets вместо (или в дополнение к) локальным файлам Excel. Это позволяет осуществлять мониторинг в режиме реального времени с любого устройства.

## Предварительные требования

- Учетная запись Google
- Python 3.11+

## Пошаговая настройка

### 1. Создайте проект Google Cloud

1. Перейдите в [Консоль Google Cloud](https://console.cloud.google.com/)
2. Создайте новый проект или выберите существующий
3. Запишите идентификатор вашего проекта (он понадобится вам позже)

### 2. Включите API Google Sheets

1. В консоли Google Cloud перейдите в **API и сервисы** > **Библиотека**
2. Найдите «API Google Sheets»
3. Щелкните по нему и нажмите **Включить**

### 3. Создайте учетную запись службы

1. Перейдите в **API и сервисы** > **Учетные данные**
2. Нажмите **Создать учетные данные** > **Учетная запись службы**
3. Заполните данные:

- Имя: `ozon-pipeline` (или любое другое имя по вашему выбору)

- Описание: `Сервисный аккаунт для конвейера Ozon SEO`
4. Нажмите **Создать и продолжить**

### 4. Создание и загрузка учетных данных

1. После создания сервисного аккаунта щелкните по нему
2. Перейдите на вкладку **Ключи**
3. Нажмите **Добавить ключ** > **Создать новый ключ**
4. Выберите формат **JSON**
5. Нажмите **Создать** - файл JSON будет загружен автоматически
6. **Важно:** Переименуйте этот файл в `google_credentials.json`
7. Переместите его в `data/google_credentials.json` в каталоге вашего проекта
8. **Никогда не добавляйте этот файл в Git!** Он содержит конфиденциальные учетные данные

### 5. Создание электронной таблицы Google

1. Перейдите в [Google Sheets](https://sheets.google.com/)
2. Создайте новую электронную таблицу
3. Назовите ее (например, "Прогресс конвейера Ozon")
4. **Получение ID электронной таблицы:**

- URL выглядит так: `https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit`

- Скопируйте часть `SPREADSHEET_ID` (длинная строка между `/d/` и `/edit`)

### 6. Предоставьте доступ к электронной таблице сервисному аккаунту

1. Откройте загруженный файл `google_credentials.json`
2. Найдите поле `client_email` (выглядит как `ozon-pipeline@project-id.iam.gserviceaccount.com`)
3. Вернитесь к своей электронной таблице Google
4. Нажмите кнопку **Поделиться**
5. Вставьте адрес электронной почты сервисного аккаунта
6. Предоставьте ему права **редактора**
7. Нажмите **Отправить**

### 7. Настройка переменных среды

Добавьте следующее в ваш файл `.env` файл:

```bash
# API Google Sheets
GOOGLE_CREDENTIALS_PATH=data/google_credentials.json
GOOGLE_SPREADSHEET_ID=your_spreadsheet_id_here
GOOGLE_WORKSHEET_NAME=Sheet1
```

Замените `your_spreadsheet_id_here` на идентификатор, скопированный на шаге 5.

### 8. Установка зависимостей

```bash
pip install gspread>=6.1.2 google-auth>=2.25.0
```

Или обновите из requirements.txt:
```bash
pip install -r requirements.txt
```

### 9. Проверка соединения

Запустите конвейер с `--limit 1` для проверки:

```bash
python -m src.main --input-file data/in/input.xlsx --limit 1 --no-upload
```

В случае успеха вы должны увидеть:
- `Подключенные таблицы Google: Лист 1 + Завершено` в консоли
- Новую строку в вашей электронной таблице Google с данными SKU
- Автоматически созданный лист «Завершено»

## Структура таблиц Google

Конвейер автоматически создает **два листа**:

### 1. Основной лист (по умолчанию: «Лист 1»)

Все SKU с полной информацией об отслеживании:

| Столбец | Описание |

|--------|-------------|

| sku | SKU Ozon |

| name | Название продукта |

| category | Категория/тип продукта |

| status | Статус обработки (В ПРОЦЕССЕ, ОК, ОШИБКА* и т. д.) |

| started_at | ISO-метка времени начала обработки |

| finished_at | Отметка времени ISO, когда обработка завершена |

| has_description | "Да", если описание было сгенерировано |

| competitor_skus | Список SKU конкурентов, разделенных запятыми |

| competitor_sellers | Список названий конкурентов, разделенных запятыми |

| keywords_count | Количество использованных ключевых слов |

| error | Сообщение об ошибке (если есть) |

### 2. Заполненная таблица

**Только SKU с сгенерированными описаниями!** Это идеально подходит для:
- Быстрой фильтрации товаров, готовых к загрузке
- Экспорта в другие системы
- Мониторинга прогресса

| Столбец | Описание |

|--------|-------------|

| sku | SKU Ozon |

| name | Название продукта |

| category | Категория/тип продукта |

| completed_at | Отметка времени ISO, когда было сгенерировано описание |

| keywords_count | Количество использованных ключевых слов |

| competitor_skus | Список SKU конкурентов, разделенных запятыми |

## Режимы синхронизации

Рабочий лист «Завершено» можно обновить двумя способами:

### Режим реального времени (по умолчанию)

Завершенные SKU добавляются в рабочий лист «Завершено» **сразу же** после генерации их описания.

```bash
# Это поведение по умолчанию
python -m src.main --input-file data/in/input.xlsx
```

**Преимущества:**
- Отслеживание прогресса в реальном времени
- Многократные запуски не дублируют записи
- Возможность мониторинга во время выполнения конвейера

**Недостатки:**
- Больше вызовов API во время выполнения
- Немного медленнее (незначительное влияние)

### Режим завершения конвейера

Завершенные SKU синхронизируются **один раз в конце** выполнения конвейера.

```bash
# Использовать флаг --sync-completed-end
python -m src.main --input-file data/in/input.xlsx --sync-completed-end
```