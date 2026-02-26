"""
MPStats Selenium Automation Module

Simplified MPStats automation using Selenium CDP.
Navigates to MPStats, selects SKUs, runs analysis, and downloads results.
"""

import os
import glob
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from selenium import webdriver
from selenium.webdriver.common.by import By


class MpstatsSeleniumAutomation:
    """Simple MPStats automation using Selenium CDP."""

    def __init__(self, driver: webdriver.Chrome, output_dir: Path):
        """
        Initialize MPStats automation.

        Args:
            driver: Selenium WebDriver instance
            output_dir: Directory to save downloaded files
        """
        self.driver = driver
        self.output_dir = output_dir

    async def connect(self) -> None:
        """Connect to Chrome CDP (already connected via driver)."""
        print("[MPStats] Using existing Chrome connection")

    def get_downloads_folder(self) -> str:
        """Get the Downloads folder path."""
        if os.name == 'nt':  # Windows
            downloads = os.path.join(os.path.expanduser('~'), 'Downloads')
            if not os.path.exists(downloads):
                userprofile = os.environ.get('USERPROFILE', '')
                if userprofile:
                    downloads = os.path.join(userprofile, 'Downloads')
            return downloads
        else:
            return os.path.join(os.path.expanduser('~'), 'Downloads')

    def find_latest_download(
        self,
        downloads_path: str,
        extensions: tuple = ('.xlsx', '.csv'),
        timeout: int = 30
    ) -> Optional[str]:
        """
        Find the latest downloaded file.

        Args:
            downloads_path: Path to Downloads folder
            extensions: File extensions to monitor
            timeout: Maximum wait time in seconds

        Returns:
            Path to downloaded file or None
        """
        print(f"[MPStats] Monitoring Downloads folder: {downloads_path}")

        initial_files = set()
        for ext in extensions:
            initial_files.update(glob.glob(os.path.join(downloads_path, f'*{ext}')))

        print(f"[MPStats] Initial files count: {len(initial_files)}")

        start_time = time.time()
        latest_file = None

        while time.time() - start_time < timeout:
            current_files = set()
            for ext in extensions:
                current_files.update(glob.glob(os.path.join(downloads_path, f'*{ext}')))

            new_files = current_files - initial_files

            if new_files:
                latest_file = max(new_files, key=os.path.getmtime)
                print(f"[MPStats] Found new file: {os.path.basename(latest_file)}")
                return latest_file

            time.sleep(1)

        print("[MPStats] No new file found within timeout")
        return None

    def process_download(self, downloaded_file: str) -> Optional[str]:
        """
        Process downloaded file - copy to output directory.

        Args:
            downloaded_file: Path to downloaded file

        Returns:
            Path to copied file or None
        """
        if not downloaded_file or not os.path.exists(downloaded_file):
            print("[MPStats] ERROR: File not found")
            return None

        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            original_name = os.path.basename(downloaded_file)
            name, ext = os.path.splitext(original_name)
            new_filename = f"mpstats_expansion_{timestamp}{ext}"
            new_path = self.output_dir / new_filename

            shutil.copy2(downloaded_file, new_path)
            print(f"[MPStats] File copied to: {new_path}")
            return str(new_path)
        except Exception as e:
            print(f"[MPStats] ERROR: Could not copy file: {e}")
            return None

    async def run_analysis(
        self,
        skus: List[str],
        enable_similar_products: bool = True,
        enable_best_clusters: bool = True
    ) -> Dict[str, Any]:
        """
        Run complete MPStats analysis workflow.

        Args:
            skus: List of SKU to analyze
            enable_similar_products: Enable "Add similar products" checkbox
            enable_best_clusters: Enable "Лучшие в кластерах" toggle

        Returns:
            Dictionary with results including downloaded file path
        """
        result = {
            'success': False,
            'error': None,
            'skus_processed': len(skus),
            'download_file': None
        }

        try:
            # Navigate to page
            print("[MPStats] Navigating to page...")
            self.driver.get("https://mpstats.io/seo/keywords/expanding")
            time.sleep(5)
            print("[MPStats] Page loaded")

            # Select Ozon platform
            print("[MPStats] Selecting Ozon platform...")
            self.driver.execute_script("document.getElementById('mp-multiselect').click()")
            time.sleep(1)

            ozon_selected = self.driver.execute_script("""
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
            textareas = self.driver.find_elements(By.TAG_NAME, 'textarea')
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
                checkbox_clicked = self.driver.execute_script("""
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
            submit_clicked = self.driver.execute_script("""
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
                toggle_clicked = self.driver.execute_script("""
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
                    self.driver.execute_script("""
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

                    toggle_clicked = self.driver.execute_script("""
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
            self.driver.execute_script("""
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
            second_clicked = self.driver.execute_script("""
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

            downloads_folder = self.get_downloads_folder()
            downloaded_file = self.find_latest_download(downloads_folder, timeout=30)

            if downloaded_file:
                print(f"[MPStats] Downloaded: {os.path.basename(downloaded_file)}")

                output_file = self.process_download(downloaded_file)

                if output_file:
                    result['success'] = True
                    result['download_file'] = output_file
                else:
                    result['error'] = "Could not process file"
            else:
                result['error'] = "Download not detected or timeout"

        except Exception as e:
            print(f"[MPStats] ERROR: {e}")
            result['error'] = str(e)

        return result
