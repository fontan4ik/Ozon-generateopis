"""Adapter for Selenium WebDriver to provide Playwright-like API."""

from typing import Optional, List, Any
from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.webelement import WebElement
from selenium.common.exceptions import TimeoutException
import time


class SeleniumPageAdapter:
    """Adapter to provide Playwright-like API over Selenium WebDriver."""

    def __init__(self, driver: WebDriver):
        self.driver = driver
        self._wait_timeout = 30

    async def fill(self, selector: str, value: str) -> None:
        """Fill form field with value."""
        try:
            element = WebDriverWait(self.driver, self._wait_timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
            element.clear()
            element.send_keys(value)
        except TimeoutException:
            raise Exception(f"Timeout waiting for element: {selector}")

    async def click(self, selector: str) -> None:
        """Click on element."""
        try:
            element = WebDriverWait(self.driver, self._wait_timeout).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
            )
            element.click()
        except TimeoutException:
            raise Exception(f"Timeout waiting for clickable element: {selector}")

    async def goto(self, url: str) -> None:
        """Navigate to URL."""
        self.driver.get(url)

    async def title(self) -> str:
        """Get page title."""
        return self.driver.title

    async def url(self) -> str:
        """Get current URL."""
        return self.driver.current_url

    async def wait_for_selector(self, selector: str, timeout: int = 30000) -> None:
        """Wait for selector to appear."""
        try:
            WebDriverWait(self.driver, timeout / 1000).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
        except TimeoutException:
            raise Exception(f"Timeout waiting for selector: {selector}")

    async def wait_for_load_state(self, state: str = "networkidle", timeout: int = 30000) -> None:
        """Wait for page load state."""
        time.sleep(2)

    async def wait_for_timeout(self, timeout_ms: int) -> None:
        """Wait for specified timeout."""
        time.sleep(timeout_ms / 1000)

    async def query_selector(self, selector: str) -> Optional["LocatorAdapter"]:
        """Query for single element."""
        try:
            element = self.driver.find_element(By.CSS_SELECTOR, selector)
            return LocatorAdapter(self.driver, selector, self._wait_timeout)
        except Exception:
            return None

    async def locator(self, selector: str) -> "LocatorAdapter":
        """Get locator for element."""
        return LocatorAdapter(self.driver, selector, self._wait_timeout)

    async def screenshot(self, path: str, full_page: bool = False) -> None:
        """Take screenshot."""
        if full_page:
            self.driver.save_screenshot(path)
        else:
            self.driver.save_screenshot(path)

    async def close(self) -> None:
        """Close page."""
        pass


class LocatorAdapter:
    """Adapter for Playwright Locator over Selenium."""

    def __init__(self, driver: WebDriver, selector: str, timeout: int):
        self.driver = driver
        self.selector = selector
        self.timeout = timeout
        self._element = None

    async def wait_for(self, timeout: int = 30000) -> "LocatorAdapter":
        """Wait for locator."""
        try:
            element = WebDriverWait(self.driver, timeout / 1000).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, self.selector))
            )
            return LocatorAdapter(self.driver, self.selector, self.timeout)
        except TimeoutException:
            raise Exception(f"Timeout waiting for locator: {self.selector}")

    async def count(self) -> int:
        """Count matching elements."""
        return len(self.driver.find_elements(By.CSS_SELECTOR, self.selector))

    async def nth(self, index: int) -> "LocatorAdapter":
        """Get nth matching element."""
        elements = self.driver.find_elements(By.CSS_SELECTOR, self.selector)
        if index < len(elements):
            element = elements[index]
            return LocatorAdapter(self.driver, self.selector, self.timeout)
        raise Exception(f"Element at index {index} not found")

    @property
    def first(self) -> "LocatorAdapter":
        """Get first matching element."""
        return LocatorAdapter(self.driver, f"{self.selector}:nth-child(1)", self.timeout)

    async def click(self) -> None:
        """Click on element."""
        try:
            element = WebDriverWait(self.driver, self.timeout).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, self.selector))
            )
            element.click()
        except TimeoutException:
            raise Exception(f"Timeout waiting for clickable element: {self.selector}")

    async def inner_text(self) -> str:
        """Get inner text."""
        element = WebDriverWait(self.driver, self.timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, self.selector))
        )
        return element.text

    async def text_content(self) -> str:
        """Get text content."""
        return await self.inner_text()

    async def get_attribute(self, name: str) -> Optional[str]:
        """Get element attribute."""
        element = WebDriverWait(self.driver, self.timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, self.selector))
        )
        return element.get_attribute(name)

    async def is_visible(self) -> bool:
        """Check if element is visible."""
        try:
            element = WebDriverWait(self.driver, 1).until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, self.selector))
            )
            return True
        except TimeoutException:
            return False

    async def all(self) -> List["LocatorAdapter"]:
        """Get all matching elements."""
        elements = self.driver.find_elements(By.CSS_SELECTOR, self.selector)
        return [LocatorAdapter(self.driver, f"{self.selector}:nth-child({i+1})", self.timeout) for i in range(len(elements))]
