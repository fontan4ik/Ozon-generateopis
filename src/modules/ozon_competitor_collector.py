import time
"""Ozon competitor collection via UI automation."""

from pathlib import Path
from typing import List, Dict, Any, Set, Union, Optional
import re
import asyncio

from src.exceptions import PipelineStepError
from src.modules.browser_selenium import BrowserManager
from src.utils import ensure_dir
from src.status import STATUS_OK


class OzonCompetitorCollector:
    """Collects 3 unique competitors for a given product category on Ozon."""

    def __init__(self, browser_manager: Any, sku_artifact_dir: Path):
        """Initialize collector with browser and artifact directory."""
        self.browser = browser_manager
        self.sku_dir = sku_artifact_dir
        self.competitors_raw: List[Dict[str, Any]] = []

    async def search(self, category: str, max_candidates: int = 30) -> List[str]:
        """Search category and collect product URLs."""
        try:
            page = await self.browser.get_page()

            await page.goto("https://www.ozon.ru")
            await page.wait_for_load_state("networkidle")

            await page.fill("input[placeholder=\"Искать на Ozон\"]", category)
            await page.click("input[placeholder='Искать на Ozон'] ~ button")
            await page.wait_for_load_state("networkidle")

            await page.wait_for_timeout(3000)

            product_links = await page.locator('a[href*="/product/"]').all()
            candidate_urls = [link.get_attribute("href") for link in product_links[:max_candidates] if link.get_attribute("href")]

            return candidate_urls

        except TimeoutError:
            raise PipelineStepError(
                "ozon_search",
                f"Timeout waiting for search results for category: {category}",
                {"category": category}
            )
        except Exception as e:
            raise PipelineStepError(
                "ozon_search",
                f"Failed to search category: {category}",
                {"category": category, "error": str(e)}
            ) from e

    async def extract_competitor_info(self, product_url: str) -> Dict[str, Any]:
        """Extract seller_name and competitor SKU from product page."""
        try:
            page = await self.browser.get_page()
            await page.goto(product_url)
            await page.wait_for_load_state("networkidle")

            sku = self._extract_sku_from_url(product_url)
            seller_name = "OZON"

            seller_element = await page.query_selector('div:has-text("Магазин")')
            if seller_element:
                seller_text = await seller_element.inner_text()
                seller_name = self._extract_seller_name(seller_text)
            else:
                sku_button = await page.query_selector('button:has-text("Артикул:")')
                if sku_button:
                    seller_text = await sku_button.inner_text()

            status = STATUS_OK

            return {
                "url": product_url,
                "seller_name": seller_name,
                "competitor_ozon_sku": sku,
                "status": status
            }

        except TimeoutError:
            return {
                "url": product_url,
                "seller_name": None,
                "competitor_ozon_sku": None,
                "status": "OZON_SKU_NOT_FOUND",
                "error": "Timeout loading product page"
            }
        except Exception as e:
            return {
                "url": product_url,
                "seller_name": None,
                "competitor_ozon_sku": None,
                "status": "OZON_SELLER_NOT_FOUND",
                "error": str(e)
            }

    def _extract_sku_from_url(self, url: str) -> Optional[str]:
        """Extract SKU from product URL."""
        match = re.search(r'/product/.*-(\d+)/', url)
        if match:
            return match.group(1)
        return None

    def _extract_seller_name(self, seller_text: str) -> str:
        """Extract seller name from seller info text."""
        cleaned = seller_text.replace("Магазин:", "").strip()
        if '"' in cleaned:
            match = re.search(r'"([^"]+)"', cleaned)
            if match:
                return match.group(1).strip()
        parts = cleaned.split('"')
        if parts:
            return parts[0].strip()
        return cleaned[:50]

    async def collect_competitors(
        self,
        category: str,
        ozon_sku: str,
        max_candidates: int = 30
    ) -> List[Dict[str, Any]]:
        """Collect first 3 unique competitors for given category."""
        self.competitors_raw = []

        candidate_urls = await self.search(category, max_candidates)

        if len(candidate_urls) == 0:
            return [{
                "url": None,
                "seller_name": None,
                "competitor_ozon_sku": None,
                "status": "OZON_NO_RESULTS",
                "error": f"No search results for category: {category}"
            }]

        unique_sellers: Set[str] = set()
        collected = []

        for url in candidate_urls:
            if len(unique_sellers) >= 3:
                break

            if not url or "/category/" in url or "/highlight/" in url:
                continue

            competitor_info = await self.extract_competitor_info(url)

            if competitor_info["status"] != STATUS_OK:
                self.competitors_raw.append(competitor_info)
                continue

            seller_name = competitor_info["seller_name"].lower().strip()

            if seller_name in unique_sellers:
                self.competitors_raw.append(competitor_info)
                continue

            unique_sellers.add(seller_name)
            collected.append(competitor_info)
            self.competitors_raw.append(competitor_info)

        if len(collected) < 3:
            all_errors = [c for c in self.competitors_raw if c.get("error")]
            error_messages = "\n".join([f"- {c.get('status')}: {c.get('error')}" for c in all_errors[:3]])

            return [{
                "url": None,
                "seller_name": None,
                "competitor_ozon_sku": None,
                "status": "NOT_ENOUGH_COMPETITORS",
                "error": f"Found only {len(collected)} unique sellers. Errors:\n{error_messages}"
            }]

        self._save_competitors_raw()
        return collected

    def _save_competitors_raw(self) -> None:
        """Save raw competitor data to artifact file."""
        ensure_dir(self.sku_dir)
        raw_path = self.sku_dir / "competitors_raw.json"
        import json
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump(self.competitors_raw, f, ensure_ascii=False, indent=2)

    def get_competitor_skus(self) -> List[str]:
        """Get list of competitor SKUs."""
        return [c["competitor_ozon_sku"] for c in self.competitors_raw if c.get("competitor_ozon_sku")]

    def get_competitor_sellers(self) -> List[str]:
        """Get list of unique seller names."""
        sellers = set()
        for c in self.competitors_raw:
            if c.get("seller_name"):
                sellers.add(c["seller_name"])
        return list(sellers)
