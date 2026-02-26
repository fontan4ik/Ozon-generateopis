"""Browser manager for CDP connection to Chrome using Selenium."""

import asyncio
import os
from pathlib import Path
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from src.exceptions import PipelineStepError
from src.modules.selenium_adapter import SeleniumPageAdapter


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
        self._driver: Optional[webdriver.Chrome] = None
        self._page_adapter: Optional[SeleniumPageAdapter] = None
        self._lock = asyncio.Lock()

    def connect_sync(self) -> None:
        """Connect to Chrome via CDP (synchronous)."""
        if self._driver is not None:
            return

        cdp_url = os.getenv("CDP_URL", "http://localhost:9222")

        try:
            options = Options()
            options.add_experimental_option("debuggerAddress", "localhost:9222")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")

            self._driver = webdriver.Chrome(options=options)
            self._page_adapter = SeleniumPageAdapter(self._driver)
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

    def get_page_sync(self) -> SeleniumPageAdapter:
        """Get current page (synchronous)."""
        if self._driver is None:
            self.connect_sync()
        if self._page_adapter is None:
            self._page_adapter = SeleniumPageAdapter(self._driver)
        return self._page_adapter

    async def get_page(self) -> SeleniumPageAdapter:
        """Get current page."""
        async with self._lock:
            return await asyncio.to_thread(self.get_page_sync)

    def close_sync(self) -> None:
        """Close browser connection (synchronous)."""
        if self._driver:
            self._driver.quit()
            self._driver = None
            self._page_adapter = None

    async def close(self) -> None:
        """Close browser connection."""
        async with self._lock:
            await asyncio.to_thread(self.close_sync)
