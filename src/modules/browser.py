"""Browser manager for CDP connection to Chrome."""

import asyncio
import os
import sys
from pathlib import Path
from typing import Optional

from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from playwright.sync_api import Error as PlaywrightError

from src.exceptions import PipelineStepError

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "0"


class BrowserManager:
    """Singleton browser manager for CDP connection."""

    _instance: Optional["BrowserManager"] = None

    def __new__(cls):
        """Create or get singleton instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize manager."""
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional["Page"] = None
        self._playwright = None
        self._playwright_obj = None
        self._lock = asyncio.Lock()

    def connect_sync(self) -> None:
        """Connect to Chrome via CDP (synchronous)."""
        if self._browser is not None:
            return

        cdp_url = os.getenv("CDP_URL", "http://localhost:9222")

        try:
            self._playwright = sync_playwright()
            self._playwright_obj = self._playwright.start()
            self._browser = self._playwright_obj.chromium.connect_over_cdp(cdp_url)
            self._context = self._browser.contexts[0]
            self._page = self._context.new_page()
        except PlaywrightError as e:
            raise PipelineStepError(
                "browser_connect",
                f"Failed to connect to Chrome via CDP: {e}",
                {"cdp_url": cdp_url, "error": str(e)}
            ) from e
        except Exception as e:
            raise PipelineStepError(
                "browser_connect",
                f"Failed to connect to Chrome via CDP: {str(e)}",
                {"cdp_url": cdp_url, "error": str(e)}
            ) from e

    async def connect(self) -> None:
        """Connect to Chrome via CDP."""
        async with self._lock:
            await asyncio.to_thread(self.connect_sync)

    def get_page_sync(self) -> "Page":
        """Get or create a page (synchronous)."""
        if self._page is None:
            if self._context is None:
                self.connect_sync()
            self._page = self._context.new_page()
        return self._page

    async def get_page(self) -> "Page":
        """Get or create a page."""
        async with self._lock:
            return await asyncio.to_thread(self.get_page_sync)

    def close_sync(self) -> None:
        """Close browser connection (synchronous)."""
        if self._browser:
            self._browser.close()
            self._browser = None
            self._context = None
            self._page = None
        if self._playwright:
            self._playwright.stop()
            self._playwright = None
            self._playwright_obj = None

    async def close(self) -> None:
        """Close browser connection."""
        async with self._lock:
            await asyncio.to_thread(self.close_sync)
