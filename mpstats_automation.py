#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MPStats automation - Enhanced with better element detection and file download handling."""

import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import time
import os
import glob
import shutil
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any


def get_downloads_folder():
    """Get the Downloads folder path."""
    if sys.platform == 'win32':
        downloads = os.path.join(os.path.expanduser('~'), 'Downloads')
        if not os.path.exists(downloads):
            userprofile = os.environ.get('USERPROFILE', '')
            if userprofile:
                downloads = os.path.join(userprofile, 'Downloads')
        return downloads
    else:
        return os.path.join(os.path.expanduser('~'), 'Downloads')


def find_latest_download(downloads_path, extensions=('.xlsx', '.csv'), timeout=30):
    """Find the latest downloaded file."""
    print(f"[*] Monitoring Downloads folder: {downloads_path}")

    initial_files = set()
    for ext in extensions:
        initial_files.update(glob.glob(os.path.join(downloads_path, f'*{ext}')))

    print(f"[*] Initial files count: {len(initial_files)}")

    start_time = time.time()
    latest_file = None

    while time.time() - start_time < timeout:
        current_files = set()
        for ext in extensions:
            current_files.update(glob.glob(os.path.join(downloads_path, f'*{ext}')))

        new_files = current_files - initial_files

        if new_files:
            latest_file = max(new_files, key=os.path.getmtime)
            print(f"[OK] Found new file: {os.path.basename(latest_file)}")
            return latest_file

        time.sleep(1)

    print("[WARNING] No new file found within timeout")
    return None


def process_downloaded_file(file_path, output_dir='c:\\AI\\Work1'):
    """Process the downloaded file - move to output directory."""
    if not file_path or not os.path.exists(file_path):
        print("[ERROR] File not found")
        return None

    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    original_name = os.path.basename(file_path)
    name, ext = os.path.splitext(original_name)
    new_filename = f"mpstats_expansion_{timestamp}{ext}"
    new_path = os.path.join(output_dir, new_filename)

    try:
        shutil.copy2(file_path, new_path)
        print(f"[OK] File copied to: {new_path}")
        return new_path
    except Exception as e:
        print(f"[ERROR] Could not copy file: {e}")
        return None


def run_mpstats_analysis(
    driver: webdriver.Chrome,
    skus: List[str],
    output_dir: str = None,
    enable_similar_products: bool = True,
    enable_best_clusters: bool = True
) -> Dict[str, Any]:
    """
    Run MPStats analysis workflow.

    Args:
        driver: Selenium WebDriver instance
        skus: List of SKUs to analyze
        output_dir: Directory to save downloaded file
        enable_similar_products: Enable "Add similar products" checkbox
        enable_best_clusters: Enable "Лучшие в кластерах" toggle

    Returns:
        Dictionary with results
    """
    result = {
        'success': False,
        'error': None,
        'skus_processed': len(skus),
        'download_file': None
    }

    try:
        # Navigate to MPStats
        print("[MPStats] Navigating to page...")
        driver.get("https://mpstats.io/seo/keywords/expanding")
        time.sleep(5)
        print("[MPStats] Page loaded")

        # Select Ozon platform
        print("[MPStats] Selecting Ozon platform...")
        driver.execute_script("document.getElementById('mp-multiselect').click()")
        time.sleep(1)

        ozon_selected = driver.execute_script("""
            const allElements = document.querySelectorAll('*');
            for (let elem of allElements) {
                const className = elem.className ? elem.className.toString() : '';
                const text = (elem.textContent || '').trim();
                if (elem.tagName === 'DIV' && className.includes('u3aCB') && text === 'Ozon') {
                    elem.click();
                    return true;
                }
            }
            return false;
        """)

        if ozon_selected:
            print("[MPStats] Ozon selected")
        else:
            print("[MPStats] WARNING: Could not select Ozon")

        time.sleep(2)

        # Enter SKUs
        print(f"[MPStats] Entering {len(skus)} SKUs...")
        textareas = driver.find_elements(By.TAG_NAME, 'textarea')
        for ta in textareas:
            placeholder = ta.get_attribute('placeholder') or ''
            if 'SKU' in placeholder or 'товар' in placeholder.lower():
                sku_text = '\n'.join(str(sku) for sku in skus)
                ta.clear()
                ta.send_keys(sku_text)
                print(f"[MPStats] SKUs entered")
                time.sleep(1)
                break

        # Enable "Add similar products"
        if enable_similar_products:
            print("[MPStats] Enabling 'Add similar products'...")
            checkbox_clicked = driver.execute_script("""
                const labels = document.querySelectorAll('label');
                const inputs = document.querySelectorAll('input[type="checkbox"]');

                for (let label of labels) {
                    const text = (label.textContent || '').trim();
                    if (text === 'Добавить похожие товары' || text.includes('Добавить похожие товары')) {
                        label.click();
                        return true;
                    }
                }

                for (let input of inputs) {
                    const parent = input.parentElement;
                    if (parent) {
                        const text = (parent.textContent || '').trim();
                        if (text.includes('Добавить похожие товары')) {
                            input.click();
                            return true;
                        }
                    }
                }

                return false;
            """)

            if checkbox_clicked:
                print("[MPStats] Checkbox activated")
            else:
                print("[MPStats] WARNING: Could not activate checkbox")

        # Click "Подобрать запросы"
        print("[MPStats] Clicking 'Подобрать запросы' button...")
        submit_clicked = driver.execute_script("""
            const buttons = Array.from(document.querySelectorAll('button'));
            for (let btn of buttons) {
                const text = (btn.textContent || '').trim();
                if (text === 'Подобрать запросы') {
                    btn.click();
                    return true;
                }
            }
            return false;
        """)

        if submit_clicked:
            print("[MPStats] Button clicked")
        else:
            print("[MPStats] ERROR: Could not click button")
            result['error'] = "Could not submit"
            return result

        time.sleep(2)

        # Wait for processing
        print("[MPStats] Waiting for processing (20 seconds)...")
        for i in range(20):
            time.sleep(1)
            print(f"     {i+1}/20...", end='\r')
        print("\n[MPStats] Processing complete")

        # Toggle "Лучшие в кластерах"
        if enable_best_clusters:
            print("[MPStats] Toggling 'Лучшие в кластерах'...")
            toggle_clicked = driver.execute_script("""
                const labels = document.querySelectorAll('label');
                for (let lbl of labels) {
                    const text = (lbl.textContent || '').trim();
                    if (text === 'Лучшие в кластерах') {
                        lbl.click();
                        return true;
                    }
                }
                return false;
            """)

            if not toggle_clicked:
                # Try on 'Слова' tab
                print("[MPStats] Not found, trying 'Слова' tab...")
                driver.execute_script("""
                    const buttons = Array.from(document.querySelectorAll('button'));
                    for (let btn of buttons) {
                        const text = (btn.textContent || '').trim();
                        if (text.includes('Слова')) {
                            btn.click();
                            return true;
                        }
                    }
                """)
                time.sleep(2)

                toggle_clicked = driver.execute_script("""
                    const labels = document.querySelectorAll('label');
                    for (let lbl of labels) {
                        const text = (lbl.textContent || '').trim();
                        if (text === 'Лучшие в кластерах') {
                            lbl.click();
                            return true;
                        }
                    }
                    return false;
                """)

            if toggle_clicked:
                print("[MPStats] Toggled")
            else:
                print("[MPStats] WARNING: Could not toggle")

        time.sleep(2)

        # Click first download button
        print("[MPStats] Clicking first 'Скачать' button...")
        driver.execute_script("""
            const buttons = Array.from(document.querySelectorAll('button'));
            for (let btn of buttons) {
                const text = (btn.textContent || '').trim();
                if (text === 'Скачать') {
                    btn.click();
                    return true;
                }
            }
        """)
        print("[MPStats] First download clicked")
        time.sleep(2)

        # Click second download button (in popup)
        print("[MPStats] Clicking second 'Скачать' button...")
        second_clicked = driver.execute_script("""
            const buttons = document.querySelectorAll('button');
            let count = 0;
            for (let btn of buttons) {
                const text = (btn.textContent || '').trim();
                const rect = btn.getBoundingClientRect();

                if (text === 'Скачать' && rect.width > 0 && rect.height > 0) {
                    count++;
                    if (count === 2) {
                        btn.click();
                        return true;
                    }
                }
            }
            return false;
        """)

        if second_clicked:
            print("[MPStats] Second download clicked!")
        else:
            print("[MPStats] WARNING: Could not click second download button")

        # Wait for download
        print("[MPStats] Waiting for file download...")

        downloads_folder = get_downloads_folder()
        downloaded_file = find_latest_download(downloads_folder, timeout=30)

        if downloaded_file:
            print(f"[MPStats] Downloaded: {os.path.basename(downloaded_file)}")

            if output_dir:
                output_file = process_downloaded_file(downloaded_file, output_dir)

                if output_file:
                    result['success'] = True
                    result['download_file'] = output_file
                else:
                    result['error'] = "Could not process file"
            else:
                result['success'] = True
                result['download_file'] = downloaded_file
        else:
            result['error'] = "Download not detected or timeout"

    except Exception as e:
        print(f"[MPStats] ERROR: {e}")
        result['error'] = str(e)

    return result


def main():
    """Main function for standalone execution."""
    import argparse

    parser = argparse.ArgumentParser(description='MPStats Automation')
    parser.add_argument('--skus', nargs='+', required=True, help='SKUs to analyze')
    parser.add_argument('--output-dir', default='c:\\AI\\Work1', help='Output directory')
    parser.add_argument('--cdp-url', default='http://localhost:9222', help='Chrome CDP URL')

    args = parser.parse_args()

    print(f"[*] Connecting to Chrome CDP at {args.cdp_url}...")
    options = Options()
    options.add_experimental_option('debuggerAddress', 'localhost:9222')
    driver = webdriver.Chrome(options=options)
    print("[OK] Connected to Chrome\n")

    try:
        result = run_mpstats_analysis(
            driver,
            skus=args.skus,
            output_dir=args.output_dir,
            enable_similar_products=True,
            enable_best_clusters=True
        )

        if result['success']:
            print(f"\n[OK] Analysis complete!")
            print(f"[*] Downloaded file: {result['download_file']}")
        else:
            print(f"\n[ERROR] Analysis failed: {result['error']}")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
