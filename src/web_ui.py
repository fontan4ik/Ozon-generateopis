import os
import streamlit as st
import pandas as pd
import sys
from dotenv import load_dotenv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from pathlib import Path
import asyncio
import time
from datetime import datetime
from src.exceptions import PipelineStepError
from src.modules.input_reader import InputReader
from src.modules.google_sheets_report import GoogleSheetsReport
from src.modules.keyword_filterer import KeywordFilterer
from src.modules.description_generator import DescriptionGenerator
from src.modules.ozon_api_client import OzonApiClient
from src.modules.ozon_selenium import find_unique_sellers
from mpstats_automation import run_mpstats_analysis
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import json

load_dotenv()

st.set_page_config(
    page_title="Ozon SEO Pipeline",
    page_icon="🛒",
    layout="wide"
)

st.title("🛒 Ozon SEO Автопайплайн")
st.markdown("""
Этот инструмент автоматизирует процесс SEO-оптимизации товаров на Ozon:
1. Сбор 3 конкурентов из категории
2. Расширение запросов через MPSTATS
3. Фильтрация по частоте (>= 2000)
4. Генерация SEO-описания через OpenRouter
5. Обновление описания через Ozon API
""")

st.sidebar.header("📊 Источник данных")

data_source = st.sidebar.radio(
    "Выберите источник SKU",
    ["📁 Загрузить файл", "📑 Google Sheets", "⌨️ Ручной ввод"],
    help="Откуда брать список товаров для обработки"
)

# Google Sheets settings
google_sheet_name = st.sidebar.text_input(
    "Лист в Google Sheets",
    value="План описаний",
    help="Название листа с планом описаний",
    disabled=(data_source != "📑 Google Sheets")
)

st.sidebar.header("⚙️ Настройки обработки")

file_upload = st.sidebar.file_uploader(
    "Загрузите файл (CSV или Excel)",
    type=['csv', 'xlsx', 'xls'],
    disabled=(data_source != "📁 Загрузить файл")
)

limit = st.sidebar.number_input(
    "Лимит товаров для обработки",
    min_value=1,
    max_value=10000,
    value=1,
    help="Оставьте 1 для тестирования"
)

skip_ready = st.sidebar.checkbox(
    "⏭️ Пропускать готовые SKU",
    value=True,
    help="Пропускать товары, уже помеченные как готовые в Google Sheets",
    disabled=(data_source != "📑 Google Sheets")
)

# Display info about data source
if data_source == "📑 Google Sheets":
    info_text = f"📑 Будут использоваться SKU из Google Sheets: '{google_sheet_name}'"
    if skip_ready:
        info_text += " (пропуск готовых)"
    st.info(info_text)

st.divider()

# Manual input section
st.subheader("🛍️ Ручной ввод товара")

col1, col2, col3 = st.columns(3)

with col1:
    ozon_sku_input = st.text_input("SKU Ozon", placeholder="123456", key="manual_sku")

with col2:
    name_input = st.text_input("Название товара", placeholder="Название вашего товара", key="manual_name")

with col3:
    type_input = st.text_input("Тип", placeholder="Например: лампочки", key="manual_type")

run_button = st.button("🚀 Запустить пайплайн", type="primary")

# Initialize Google Sheets report globally (needed for manual marking section)
google_sheets_enabled = os.getenv("GOOGLE_SPREADSHEET_ID") and os.getenv("GOOGLE_CREDENTIALS_PATH")
report = None
if google_sheets_enabled:
    try:
        report = GoogleSheetsReport(
            credentials_path=os.getenv("GOOGLE_CREDENTIALS_PATH"),
            spreadsheet_id=os.getenv("GOOGLE_SPREADSHEET_ID"),
            worksheet_name=os.getenv("GOOGLE_WORKSHEET_NAME", "Progress"),
            enabled=True,
            sync_completed_realtime=True
        )
    except Exception as e:
        pass  # Silently fail, will show error when user tries to use it

# Global log container placeholder (will be set inside run block)
_logs_container = None
_logs_list = None

def set_log_container(container, logs_list):
    """Set the log container and list for logging functions."""
    global _logs_container, _logs_list
    _logs_container = container
    _logs_list = logs_list

# Log function (needed globally for Google Sheets initialization)
def log_message(message: str, level: str = "INFO"):
    """Log message with timestamp and level."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}"

    # Store in logs list if available
    if _logs_list is not None:
        _logs_list.append(log_entry)

    # Display in container if available
    if _logs_container is not None:
        # Color coding based on level
        if level == "ERROR":
            _logs_container.markdown(f"🔴 {log_entry}")
        elif level == "SUCCESS":
            _logs_container.markdown(f"🟢 {log_entry}")
        elif level == "WARN":
            _logs_container.markdown(f"🟡 {log_entry}")
        else:
            _logs_container.markdown(f"📋 {log_entry}")

if run_button and (ozon_sku_input or file_upload or data_source == "📑 Google Sheets"):
    st.info("🔄 Запуск пайплайна...")

    progress_bar = st.progress(0)
    status_text = st.empty()

    logs_container = st.container()

    # Collect all logs for export
    logs_list = []

    # Set up logging
    set_log_container(logs_container, logs_list)

    # Log Google Sheets connection status
    if report:
        log_message("✓ Google Sheets подключен", "SUCCESS")
    elif google_sheets_enabled:
        log_message("⚠️ Не удалось подключить Google Sheets", "WARN")
    
    async def run_pipeline():
        def get_last_processed_sku() -> str | None:
            """Find the last successfully processed SKU from completed directory."""
            output_base = Path("data/out/completed")
            if not output_base.exists():
                return None

            # Get all SKU directories
            sku_dirs = [d for d in output_base.iterdir() if d.is_dir()]

            if not sku_dirs:
                return None

            # Check which SKUs have description.txt (successfully processed)
            processed_skus = []
            for sku_dir in sku_dirs:
                if (sku_dir / "description.txt").exists():
                    processed_skus.append(sku_dir.name)

            if not processed_skus:
                return None

            # Return the last one (most recently processed)
            return processed_skus[-1]

        def load_existing_keywords(type_dir: Path) -> list | None:
            """Load existing keywords from type directory."""
            keywords_path = type_dir / "keywords.txt"
            if keywords_path.exists():
                try:
                    with open(keywords_path, 'r', encoding='utf-8') as f:
                        keywords = [line.strip() for line in f if line.strip()]
                    return keywords
                except Exception as e:
                    log_message(f"  ⚠️ Ошибка чтения keywords.txt: {e}", "WARN")
            return None

        def load_existing_competitors(type_dir: Path) -> list | None:
            """Load existing competitors from type directory."""
            # Look for competitors in SKU directories within this type
            sku_dirs = [d for d in type_dir.parent.iterdir()
                        if d.is_dir() and not d.name.startswith("_type_")]
            for sku_dir in sku_dirs:
                competitors_path = sku_dir / "competitors_raw.json"
                if competitors_path.exists():
                    try:
                        with open(competitors_path, 'r', encoding='utf-8') as f:
                            return json.load(f)
                    except Exception:
                        continue
            return None

        try:
            start_time = datetime.now()
            log_message("🚀 Пайплайн запущен", "INFO")

            date_str = datetime.now().strftime("%Y-%m-%d")

            # Google Sheets mode
            if data_source == "📑 Google Sheets":
                if not report or not report.enabled:
                    log_message("❌ Google Sheets не подключен. Проверьте настройки .env", "ERROR")
                    return

                log_message(f"📑 Чтение из Google Sheets: '{google_sheet_name}'", "INFO")
                plan_skus = report.get_plan_worksheet_skus(google_sheet_name, skip_ready=skip_ready)

                if not plan_skus:
                    log_message(f"❌ Не удалось получить SKU из листа '{google_sheet_name}'", "ERROR")
                    return

                if skip_ready:
                    log_message(f"✅ Загружено {len(plan_skus)} товаров из Google Sheets (готовые пропущены)", "SUCCESS")
                else:
                    log_message(f"✅ Загружено {len(plan_skus)} товаров из Google Sheets", "SUCCESS")

                # Convert to items format (same as file mode)
                items = plan_skus[:limit]
                log_message(f"✅ К обработке: {len(items)} товаров (лимит: {limit})", "SUCCESS")

                # Group by type
                from collections import defaultdict
                types_data = defaultdict(list)
                for item in items:
                    types_data[item.get('type', 'Unknown')].append(item)

                log_message(f"📊 Группировка по типам: {len(types_data)} уникальных типов", "INFO")
                for typ, prods in types_data.items():
                    log_message(f"   • {typ}: {len(prods)} тов.", "INFO")

                # Process each type
                type_cache = {}  # type -> (competitors, keywords)
                total_items = len(items)
                processed_items = 0

                for product_type, products in types_data.items():
                    log_message(f"{'-'*60}", "INFO")
                    log_message(f"🏷️ Обработка типа: {product_type} ({len(products)} тов.)", "INFO")

                    # Check if category already processed
                    type_dir = Path(f"data/out/types/{product_type.replace('/', '_')}")
                    type_dir.mkdir(parents=True, exist_ok=True)
                    existing_keywords = load_existing_keywords(type_dir)

                    if existing_keywords:
                        # Load existing competitors and keywords
                        competitors = load_existing_competitors(type_dir)
                        keywords = existing_keywords
                        log_message(f"♻️ Использование существующих данных: {len(keywords)} ключей", "SUCCESS")
                        if competitors:
                            log_message(f"   • Загружено {len(competitors)} конкурентов", "INFO")
                    else:
                        # Process type: find competitors and keywords
                        competitors, keywords, error_msg = await process_category(product_type)

                        if error_msg:
                            log_message(f"❌ Ошибка типа '{product_type}': {error_msg}", "ERROR")
                            # Mark all products in this type as failed
                            for product in products:
                                processed_items += 1
                                progress = (processed_items / total_items) * 100
                                progress_bar.progress(progress / 100)
                                # Update Google Sheets
                                if report:
                                    report.update_sku(
                                        product['ozon_sku'],
                                        status="ERROR",
                                        error=error_msg,
                                        finished_at=True
                                    )
                            continue

                    # Cache for this type
                    type_cache[product_type] = (competitors, keywords)
                    if not existing_keywords:
                        log_message(f"✅ Тип '{product_type}': {len(keywords)} ключей, {len(competitors)} конкурентов", "SUCCESS")

                    # Process all products in this type
                    for i, product in enumerate(products, 1):
                        ozon_sku = product['ozon_sku']
                        name = product['name']

                        # Check if already processed (has description.txt)
                        sku_output_dir = Path(f"data/out/completed/{ozon_sku}")
                        if sku_output_dir.exists() and (sku_output_dir / "description.txt").exists():
                            log_message(f"⏭️ [{i}/{len(products)}] {ozon_sku}: уже обработан, пропуск", "WARN")
                            processed_items += 1
                            progress = (processed_items / total_items) * 100
                            progress_bar.progress(progress / 100)
                            continue

                        log_message(f"📦 [{i}/{len(products)}] {ozon_sku}: {name[:50] if len(name) > 50 else name}...", "INFO")

                        # Start tracking in Google Sheets
                        if report:
                            report.start_sku(ozon_sku, name, product_type)

                            # Mark as "In progress" in plan worksheet
                            if data_source == "📑 Google Sheets":
                                report.update_plan_readiness(
                                    ozon_sku,
                                    "В работе",
                                    google_sheet_name
                                )

                        await process_single_item_with_keywords(
                            ozon_sku, name, product_type,
                            competitors, keywords,
                            processed_items, total_items,
                            report  # Pass report for tracking
                        )

                        processed_items += 1
                        progress = (processed_items / total_items) * 100
                        progress_bar.progress(progress / 100)
                        status_text.text(f"Обработка {processed_items}/{total_items}: {name}")

                # Flush Google Sheets updates
                if report:
                    report.flush()
                    log_message("✓ Google Sheets обновлен", "SUCCESS")

            elif file_upload:
                log_message(f"📂 Загружен файл: {file_upload.name}", "INFO")

                tmp_dir = Path("data/tmp")
                tmp_dir.mkdir(parents=True, exist_ok=True)

                file_path = tmp_dir / f"uploaded_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

                if file_upload.name.endswith('.csv'):
                    with open(f"{file_path}.csv", 'wb') as f:
                        f.write(file_upload.getbuffer())
                    input_reader = InputReader(Path(f"{file_path}.csv"))
                else:
                    with open(f"{file_path}.xlsx", 'wb') as f:
                        f.write(file_upload.getbuffer())
                    input_reader = InputReader(Path(f"{file_path}.xlsx"))

                log_message("📖 Чтение файла...", "INFO")
                input_reader.read()
                rows = input_reader.get_rows()
                items = rows[:limit]

                log_message(f"✅ Загружено {len(items)} товаров (лимит: {limit})", "SUCCESS")

                # Check for resume point
                last_sku = get_last_processed_sku()
                if last_sku:
                    log_message(f"🔄 Найден последний обработанный SKU: {last_sku}", "INFO")
                    # Find index of last SKU in items
                    last_idx = -1
                    for i, item in enumerate(items):
                        if str(item['ozon_sku']) == str(last_sku):
                            last_idx = i
                            break

                    if last_idx >= 0 and last_idx < len(items) - 1:
                        # Resume from next item
                        items = items[last_idx + 1:]
                        log_message(f"▶️ Продолжение с {items[0]['ozon_sku']} (пропущено {last_idx + 1})", "INFO")
                    elif last_idx == len(items) - 1:
                        log_message(f"ℹ️ Все товары уже обработаны", "WARN")
                        return

                if not items:
                    log_message(f"ℹ️ Нет товаров для обработки", "WARN")
                    return

                # Group by type
                from collections import defaultdict
                types_data = defaultdict(list)
                for item in items:
                    types_data[item['type']].append(item)

                log_message(f"📊 Группировка по типам: {len(types_data)} уникальных типов", "INFO")
                for typ, prods in types_data.items():
                    log_message(f"   • {typ}: {len(prods)} тов.", "INFO")

                # Process each type
                type_cache = {}  # type -> (competitors, keywords)
                total_items = len(items)
                processed_items = 0

                for product_type, products in types_data.items():
                    log_message(f"{'-'*60}", "INFO")
                    log_message(f"🏷️ Обработка типа: {product_type} ({len(products)} тов.)", "INFO")

                    # Check if category already processed
                    type_dir = Path(f"data/out/types/{product_type.replace('/', '_')}")
                    type_dir.mkdir(parents=True, exist_ok=True)
                    existing_keywords = load_existing_keywords(type_dir)

                    if existing_keywords:
                        # Load existing competitors and keywords
                        competitors = load_existing_competitors(type_dir)
                        keywords = existing_keywords
                        log_message(f"♻️ Использование существующих данных: {len(keywords)} ключей", "SUCCESS")
                        if competitors:
                            log_message(f"   • Загружено {len(competitors)} конкурентов", "INFO")
                    else:
                        # Process type: find competitors and keywords
                        competitors, keywords, error_msg = await process_category(product_type)

                        if error_msg:
                            log_message(f"❌ Ошибка типа '{product_type}': {error_msg}", "ERROR")
                            # Mark all products in this type as failed
                            for product in products:
                                processed_items += 1
                                progress = (processed_items / total_items) * 100
                                progress_bar.progress(progress / 100)
                            continue

                    # Cache for this type
                    type_cache[product_type] = (competitors, keywords)
                    if not existing_keywords:
                        log_message(f"✅ Тип '{product_type}': {len(keywords)} ключей, {len(competitors)} конкурентов", "SUCCESS")

                    # Process all products in this type
                    for i, product in enumerate(products, 1):
                        ozon_sku = product['ozon_sku']
                        name = product['name']

                        # Check if already processed (has description.txt)
                        sku_output_dir = Path(f"data/out/completed/{ozon_sku}")
                        if sku_output_dir.exists() and (sku_output_dir / "description.txt").exists():
                            log_message(f"⏭️ [{i}/{len(products)}] {ozon_sku}: уже обработан, пропуск", "WARN")
                            processed_items += 1
                            progress = (processed_items / total_items) * 100
                            progress_bar.progress(progress / 100)
                            continue

                        log_message(f"📦 [{i}/{len(products)}] {ozon_sku}: {name[:50]}...", "INFO")

                        # Start tracking in Google Sheets
                        if report:
                            report.start_sku(ozon_sku, name, product_type)

                        await process_single_item_with_keywords(
                            ozon_sku, name, product_type,
                            competitors, keywords,
                            processed_items, total_items,
                            report
                        )

                        processed_items += 1
                        progress = (processed_items / total_items) * 100
                        progress_bar.progress(progress / 100)
                        status_text.text(f"Обработка {processed_items}/{total_items}: {name}")

            else:
                # Single item mode
                log_message("🔢 Режим одного товара", "INFO")
                ozon_sku = ozon_sku_input
                name = name_input
                product_type = type_input

                log_message(f"📦 SKU: {ozon_sku}, Тип: {product_type}", "INFO")

                # Check if category already processed
                type_dir = Path(f"data/out/types/{product_type.replace('/', '_')}")
                type_dir.mkdir(parents=True, exist_ok=True)
                existing_keywords = load_existing_keywords(type_dir)

                if existing_keywords:
                    # Load existing competitors and keywords
                    competitors = load_existing_competitors(type_dir)
                    keywords = existing_keywords
                    log_message(f"♻️ Использование существующих данных: {len(keywords)} ключей", "SUCCESS")
                    if competitors:
                        log_message(f"   • Загружено {len(competitors)} конкурентов", "INFO")

                    # Start tracking in Google Sheets
                    if report:
                        report.start_sku(ozon_sku, name, product_type)

                    await process_single_item_with_keywords(
                        ozon_sku, name, product_type,
                        competitors, keywords,
                        0, 1,
                        report
                    )
                else:
                    # Process type first
                    competitors, keywords, error_msg = await process_category(product_type)

                    if error_msg:
                        log_message(f"❌ Ошибка: {error_msg}", "ERROR")
                    else:
                        # Start tracking in Google Sheets
                        if report:
                            report.start_sku(ozon_sku, name, product_type)

                        await process_single_item_with_keywords(
                            ozon_sku, name, product_type,
                            competitors, keywords,
                            0, 1,
                            report
                        )

            # Flush Google Sheets updates
            if report:
                report.flush()
                log_message("✓ Google Sheets обновлен", "SUCCESS")

                # Show completed SKUs
                completed_skus = report.get_completed_sku_list()
                if completed_skus:
                    log_message(f"✓ Завершено SKU: {len(completed_skus)}", "SUCCESS")

            # Show execution time
            elapsed = (datetime.now() - start_time).total_seconds()
            log_message(f"⏱️ Выполнено за {elapsed:.1f} сек", "INFO")
            st.success("✅ Пайплайн завершен!")

            # Show download button for logs
            if logs_list:
                logs_text = "\n".join(logs_list)
                st.download_button(
                    data=logs_text.encode("utf-8"),
                    file_name=f"pipeline_logs_{date_str}_{datetime.now().strftime('%H%M%S')}.txt",
                    mime="text/plain",
                    key="download_logs",
                    label="📥 Скачать все логи"
                )

        except Exception as e:
            import traceback
            log_message(f"❌ Критическая ошибка: {str(e)}", "ERROR")
            log_message(f"📋 Traceback:\n{traceback.format_exc()}", "ERROR")
            st.error(f"❌ Ошибка: {str(e)}")
            raise

    async def process_category(product_type):
        """Process product type once: find competitors and get keywords."""
        driver = None
        step_start = datetime.now()

        try:
            log_message("  → Шаг 1: Подключение к браузеру", "INFO")
            options = Options()
            options.add_experimental_option('debuggerAddress', 'localhost:9222')
            driver = webdriver.Chrome(options=options)
            log_message(f"  ✅ Подключено ({(datetime.now() - step_start).total_seconds():.1f} сек)", "SUCCESS")

            log_message(f"  → Шаг 2: Поиск конкурентов: '{product_type}'", "INFO")
            step_start = datetime.now()
            competitors = find_unique_sellers(driver, product_type, max_sellers=3)

            if not competitors or len(competitors) == 0:
                return [], [], "Не удалось собрать конкурентов"

            if len(competitors) < 3:
                return [], [], f"Найдено только {len(competitors)} уникальных продавцов"

            competitor_skus = [c["sku"] for c in competitors if c.get("sku")]
            log_message(f"  ✅ Найдено: {len(competitors)} конкурентов, SKU: {competitor_skus} ({(datetime.now() - step_start).total_seconds():.1f} сек)", "SUCCESS")

            log_message("  → Шаг 3: Запуск MPSTATS...", "INFO")
            step_start = datetime.now()

            # Type directory for MPSTATS output (new structure)
            type_dir = Path(f"data/out/types/{product_type.replace('/', '_')}")
            type_dir.mkdir(parents=True, exist_ok=True)

            mpstats_result = run_mpstats_analysis(
                driver,
                skus=competitor_skus,
                output_dir=str(type_dir),
                enable_similar_products=True,
                enable_best_clusters=True
            )

            if not mpstats_result['success']:
                error = mpstats_result.get('error', 'Unknown MPStats error')
                log_message(f"  ❌ MPSTATS ошибка: {error}", "ERROR")
                return [], [], error

            mpstats_csv_path = mpstats_result.get('download_file')
            log_message(f"  ✅ MPSTATS: {Path(mpstats_csv_path).name} ({(datetime.now() - step_start).total_seconds():.1f} сек)", "SUCCESS")

            log_message("  → Шаг 4: Фильтрация ключевых слов...", "INFO")
            step_start = datetime.now()
            keyword_filterer = KeywordFilterer(mpstats_csv_path)
            keywords = keyword_filterer.process()
            keyword_filterer.save_keywords(type_dir / "keywords.txt", keywords)

            stats = keyword_filterer.get_statistics()
            log_message(f"  ✅ Отфильтровано: {len(keywords)} ключей из {stats['total_rows']} строк ({(datetime.now() - step_start).total_seconds():.1f} сек)", "SUCCESS")

            if not keywords:
                log_message(f"  ⚠️  Нет ключей после фильтрации (мин. частота: {stats['min_frequency']})", "WARN")
                return competitors, [], "Нет ключевых слов после фильтрации"

            return competitors, keywords, None

        except Exception as e:
            import traceback
            error_msg = f"Ошибка: {str(e)}"
            log_message(f"  ❌ {error_msg}", "ERROR")
            log_message(f"  📋 Traceback:\n{traceback.format_exc()}", "ERROR")
            return [], [], error_msg
        finally:
            if driver:
                driver.quit()
                log_message("  → Браузер закрыт", "INFO")

    async def process_single_item_with_keywords(ozon_sku, name, product_type, competitors, keywords, idx, total, report=None):
        """Process single SKU using pre-fetched competitors and keywords."""
        step_start = datetime.now()
        try:
            output_dir = Path(f"data/out/completed/{ozon_sku}")
            output_dir.mkdir(parents=True, exist_ok=True)

            log_message(f"  → Шаг 5: Сохранение артефактов для SKU {ozon_sku}", "INFO")
            with open(output_dir / "competitors_raw.json", "w", encoding="utf-8") as f:
                json.dump(competitors, f, ensure_ascii=False, indent=2)

            with open(output_dir / "keywords.txt", "w", encoding="utf-8") as f:
                for keyword in keywords:
                    f.write(f"{keyword}\n")
            log_message(f"  ✅ Артефакты сохранены ({(datetime.now() - step_start).total_seconds():.1f} сек)", "SUCCESS")

            log_message(f"  → Шаг 6: Генерация SEO-описания ({len(keywords)} ключей)", "INFO")
            step_start = datetime.now()
            description_generator = DescriptionGenerator()
            description = await description_generator.generate(name, keywords)
            description_generator.save_description(output_dir / "description.txt", description)
            log_message(f"  ✅ Описание: {len(description)} символов ({(datetime.now() - step_start).total_seconds():.1f} сек)", "SUCCESS")

            # Update Google Sheets with progress
            if report:
                report.update_sku(
                    ozon_sku,
                    has_description=True,
                    keywords_count=len(keywords)
                )

            # Step 7: Upload to Ozon (always)
            log_message(f"  → Шаг 7: Обновление описания на Ozon", "INFO")
            step_start = datetime.now()
            ozon_api = OzonApiClient()
            product_id, offer_id = ozon_api.resolve_product_id_from_sku(ozon_sku)

            if offer_id:
                update_result = ozon_api.update_description(offer_id, description)

                if update_result['status'] == 'OK':
                    task_id = update_result['result'].get('task_id', 'N/A')
                    log_message(f"  ✅ Обновлено (task_id: {task_id}) ({(datetime.now() - step_start).total_seconds():.1f} сек)", "SUCCESS")

                    # Update Google Sheets with success status
                    if report:
                        report.update_sku(
                            ozon_sku,
                            status="OK",
                            finished_at=True
                        )

                        # Also update plan worksheet if we're reading from Google Sheets
                        if data_source == "📑 Google Sheets":
                            report.update_plan_readiness(
                                ozon_sku,
                                "Готово",
                                google_sheet_name
                            )
                else:
                    error = update_result.get('error', '')
                    log_message(f"  ⚠️ Ошибка обновления: {error}", "WARN")

                    # Update Google Sheets with error
                    if report:
                        report.update_sku(
                            ozon_sku,
                            status="ERROR",
                            error=error,
                            finished_at=True
                        )

                        # Update plan worksheet with error
                        if data_source == "📑 Google Sheets":
                            report.update_plan_readiness(
                                ozon_sku,
                                f"Ошибка: {error[:50]}",
                                google_sheet_name
                            )
            else:
                log_message(f"  ⚠️ offer_id не найден для SKU {ozon_sku}", "WARN")

                # Update Google Sheets with error
                if report:
                    report.update_sku(
                        ozon_sku,
                        status="ERROR",
                        error="offer_id не найден",
                        finished_at=True
                    )

                    # Update plan worksheet with error
                    if data_source == "📑 Google Sheets":
                        report.update_plan_readiness(
                            ozon_sku,
                            "Ошибка: offer_id не найден",
                            google_sheet_name
                        )

            log_message(f"📂 Данные сохранены: {output_dir}", "INFO")

        except PipelineStepError as e:
            log_message(f"  ❌ Ошибка шага: {e.message}", "ERROR")
            if report:
                report.update_sku(
                    ozon_sku,
                    status="ERROR",
                    error=str(e.message),
                    finished_at=True
                )

                # Also update plan worksheet if we're reading from Google Sheets
                if data_source == "📑 Google Sheets":
                    report.update_plan_readiness(
                        ozon_sku,
                        f"Ошибка: {str(e.message)[:50]}",
                        google_sheet_name
                    )
        except Exception as e:
            log_message(f"  ❌ Неизвестная ошибка: {str(e)}", "ERROR")
            if report:
                report.update_sku(
                    ozon_sku,
                    status="ERROR",
                    error=str(e),
                    finished_at=True
                )

                # Also update plan worksheet if we're reading from Google Sheets
                if data_source == "📑 Google Sheets":
                    report.update_plan_readiness(
                        ozon_sku,
                        f"Ошибка: {str(e)[:50]}",
                        google_sheet_name
                    )

    asyncio.run(run_pipeline())

# Manual marking section
st.divider()
st.header("✋ Ручное помечание готовых SKU")

st.markdown("""
Если вы уже обработали некоторые SKU вне системы, вы можете пометить их как готовые вручную.
Они будут пропускаться при автоматической обработке.
""")

mark_sku_input = st.text_area(
    "Список SKU для помечания (по одному на строку или через запятую)",
    placeholder="123456\n789012\n345678",
    height=100,
    help="Введите артикулы Ozon, которые нужно пометить как готовые"
)

mark_sheet_name = st.text_input(
    "Лист для помечания",
    value="План описаний",
    help="В каком листе пометить эти SKU"
)

# Mark as ready (always "Готово")
mark_status = "Готово"


col_mark1, col_mark2 = st.columns(2)

with col_mark1:
    mark_button = st.button("✅ Пометить как готовые", type="secondary")

with col_mark2:
    if st.button("🔄 Показать готовые SKU"):
        if report and report.enabled:
            ready_skus = report.get_ready_skus(mark_sheet_name)
            if ready_skus:
                st.success(f"✓ Найдено {len(ready_skus)} готовых SKU:")
                st.code("\n".join(sorted(ready_skus)))
            else:
                st.info("Нет готовых SKU")
        else:
            st.error("❌ Google Sheets не подключен")

if mark_button and mark_sku_input:
    if not report or not report.enabled:
        st.error("❌ Google Sheets не подключен. Проверьте настройки .env")
    else:
        # Parse SKUs from input (split by newline, comma, or space)
        import re
        skus_to_mark = re.split(r'[\n,\s]+', mark_sku_input.strip())
        skus_to_mark = [s.strip() for s in skus_to_mark if s.strip()]

        if not skus_to_mark:
            st.warning("⚠️ Не введено ни одного SKU")
        else:
            st.info(f"🔄 Помечаю {len(skus_to_mark)} SKU как '{mark_status}'...")

            with st.spinner("Обновление Google Sheets..."):
                results = report.bulk_mark_ready(
                    skus_to_mark,
                    worksheet_name=mark_sheet_name,
                    status=mark_status
                )

            success_count = sum(1 for v in results.values() if v)
            failed_skus = [sku for sku, success in results.items() if not success]

            if success_count == len(skus_to_mark):
                st.success(f"✅ Успешно помечено {success_count} SKU!")
            elif success_count > 0:
                st.warning(f"⚠️ Помечено {success_count}/{len(skus_to_mark)} SKU")
                if failed_skus:
                    st.error(f"Не найдены: {', '.join(failed_skus[:10])}" +
                             (f" и ещё {len(failed_skus)-10}..." if len(failed_skus) > 10 else ""))
            else:
                st.error("❌ Не удалось пометить ни одного SKU. Проверьте правильность артикулов.")

elif run_button:
    st.error("❌ Пожалуйста, загрузите файл или введите данные товара")

st.divider()

st.header("📖 Инструкция")
st.markdown("""
### Как использовать:

1. **Подготовка:**
   - Запустите Chrome с CDP: `scripts/start_chrome_cdp.bat`
   - Залогиньтесь на Ozon и MPSTATS
   - Настройте Google Sheets (если используете): см. `docs/google_sheets_setup.md`

2. **Выбор режима:**
    - **📁 Загрузить файл:** CSV/Excel с колонками:
      - Стандартный формат: `ozon_sku`, `name`, `category`
      - Ozon Seller CSV: `SKU`/`Артикул`, `Название товара`, `Категория` (авто-маппинг)
    - **📑 Google Sheets:** Чтение SKU прямо из Google Tables (лист "План описаний")
    - **⌨️ Ручной ввод:** Введите SKU, название и категорию вручную

3. **Настройки:**
   - **Лимит:** сколько товаров обработать
   - **Подтвердить загрузку:** обновить описания на Ozon (осторожно!)
   - **Пропустить загрузку:** только подготовка данных (рекомендуется)

4. **Запуск:**
   - Нажмите "🚀 Запустить пайплайн"
   - Следите за прогрессом и логами в реальном времени
   - Прогресс автоматически синхронизируется с Google Sheets

### Кэширование:
- Ключевые слова сохраняются по типам: `data/out/types/<Тип>/keywords.txt`
- При повторной обработке того же типа ключи переиспользуются автоматически
- Это значительно ускоряет обработку больших партий товаров

### Результаты:
- **Артефакты:** сохраняются в `data/out/completed/<sku>/`
  - `competitors_raw.json` - собранные конкуренты
  - `keywords.txt` - отфильтрованные ключевые слова
  - `description.txt` - сгенерированное SEO-описание
- **Google Sheets:** автоматическое обновление прогресса
  - Лист "Progress": все товары со статусами
  - Лист "Completed": только готовые товары

### Структура папок:
```
data/out/
├── completed/           # Обработанные SKU
│   ├── 123456/
│   │   ├── description.txt
│   │   ├── keywords.txt
│   │   └── competitors_raw.json
│   └── 789012/
├── types/               # Кэш ключевых слов по типам
│   ├── Лампочка/
│   │   ├── keywords.txt
│   │   └── last_updated.txt
│   └── Другой тип/
└── reports/             # Отчеты и логи
```
""")

st.sidebar.header("ℹ️ О проекте")
st.sidebar.markdown("""
**Проект:** Ozon SEO Pipeline

**Версия:** 2.0.0

**Стек:**
- Python 3.11+
- Selenium (CDP)
- Streamlit
- OpenRouter AI
- Google Sheets API
- Ozon Seller API

**Новое в v2.0:**
- ✅ Google Sheets интеграция
- ✅ Кэширование ключевых слов
- ✅ Плоская структура папок
- ✅ Чтение SKU из Google Sheets

**Авторы:** OpenCode Agent
""")
