"""Demo script: Check MPSTATS login status via CDP."""

import asyncio
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from src.modules.browser import BrowserManager
from src.main import PipelineStepError


async def main():
    """Demo: Navigate to MPSTATS and check login status."""
    load_dotenv()

    browser_manager = BrowserManager()

    try:
        await browser_manager.connect()
        page = await browser_manager.get_page()

        print("Navigating to MPSTATS...")
        await page.goto("https://mpstats.io")
        await page.wait_for_load_state("networkidle")

        current_url = await browser_manager.get_current_url()
        print(f"Current URL: {current_url}")

        screenshot_dir = Path("data/out/screenshots")
        screenshot_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_path = screenshot_dir / f"mpstats_logged_in_{timestamp}.png"

        await browser_manager.save_screenshot(screenshot_path)
        print(f"\nScreenshot saved to: {screenshot_path}")

        if "/login" in current_url:
            print("\n[!] User is NOT logged in. Please login manually.")
            print("    Keep Chrome open and login to https://mpstats.io")
        else:
            print("\n[OK] User appears to be logged in!")

        await asyncio.sleep(2)
        print("\nDemo completed successfully!")

    except PipelineStepError as e:
        print(f"\nError: {e.message}")
        if e.details:
            print(f"Details: {e.details}")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {str(e)}")
        sys.exit(1)
    finally:
        await browser_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
