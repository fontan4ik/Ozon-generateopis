"""MPSTATS keyword expansion via UI automation."""

from pathlib import Path
from typing import List, Any
import asyncio

from src.exceptions import PipelineStepError
from src.modules.browser_selenium import BrowserManager
from src.status import STATUS_OK


class MpstatsRunner:
    """Runs MPSTATS keyword expansion for competitor SKUs."""

    def __init__(self, browser_manager: Any, sku_artifact_dir: Path):
        """Initialize runner with browser and artifact directory."""
        self.browser = browser_manager
        self.sku_dir = sku_artifact_dir

    async def open_query_expansion(self) -> Any:
        """Navigate to MPSTATS query expansion page."""
        try:
            page = await self.browser.get_page()

            await page.goto("https://mpstats.io/seo/keywords/expanding")
            await page.wait_for_load_state("networkidle")

            cookie_button = await page.query_selector('button:has-text("Принять")')
            if cookie_button:
                await cookie_button.click()
                await page.wait_for_timeout(1000)

            await page.wait_for_selector('textarea[placeholder*="Введите"]', timeout=10000)

            return page

        except TimeoutError:
            raise PipelineStepError(
                "mpstats_not_logged_in",
                "Not logged in to MPSTATS or page failed to load",
                {"url": "https://mpstats.io/seo/keywords/expanding"}
            )
        except Exception as e:
            raise PipelineStepError(
                "mpstats_navigation",
                f"Failed to open MPSTATS query expansion: {str(e)}",
                {"error": str(e)}
            ) from e

    async def enter_skus(
        self,
        page: Any, competitor_skus: List[str],
        enable_similar: bool = True
    ) -> None:
        """Enter competitor SKUs and enable similar products option."""
        try:
            sku_text = "\n".join(competitor_skus)

            textarea = page.locator('textarea[placeholder*="Введите"]')
            await textarea.clear()
            await textarea.fill(sku_text)

            if enable_similar:
                similar_checkbox = page.locator('input[type="checkbox"]').first
                is_checked = await similar_checkbox.is_checked()

                if not is_checked:
                    await similar_checkbox.check()

            products_button = page.locator('button:has-text("Товары")')
            await products_button.click()
            await page.wait_for_timeout(500)

        except Exception as e:
            raise PipelineStepError(
                "mpstats_input",
                f"Failed to enter SKUs in MPSTATS: {str(e)}",
                {"error": str(e)}
            ) from e

    async def run_analysis(self, page: Any) -> None:
        """Click the 'Collect Queries' button to run analysis."""
        try:
            collect_button = page.locator('button:has-text("Подобрать запросы")')
            await collect_button.click()

            await page.wait_for_timeout(2000)

            await page.wait_for_selector('button:has-text("Экспорт")', timeout=60000)

        except Exception as e:
            raise PipelineStepError(
                "mpstats_analysis",
                f"Failed to run MPSTATS analysis: {str(e)}",
                {"error": str(e)}
            ) from e

    async def download_csv(self, page: Any, output_path: Path) -> Path:
        """Download and save CSV results."""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)

            async with page.expect_download() as download_info:
                export_button = page.locator('button:has-text("Экспорт")')
                await export_button.click()

            downloaded_path = await download_info.save_as(output_path)

            return downloaded_path

        except Exception as e:
            raise PipelineStepError(
                "mpstats_download",
                f"Failed to download CSV from MPSTATS: {str(e)}",
                {"error": str(e)}
            ) from e

    async def run_full_analysis(
        self,
        competitor_skus: List[str],
        output_filename: str = "mpstats.csv"
    ) -> Path:
        """Run complete MPSTATS keyword expansion workflow."""
        page = await self.open_query_expansion()

        await self.enter_skus(page, competitor_skus, enable_similar=True)

        await self.run_analysis(page)

        output_path = self.sku_dir / output_filename
        csv_path = await self.download_csv(page, output_path)

        return csv_path
