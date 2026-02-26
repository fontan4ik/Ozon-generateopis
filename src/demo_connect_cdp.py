"""Demo script: Connect to Chrome via CDP and navigate to Ozon."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from src.modules.browser import BrowserManager
from src.main import PipelineStepError


async def main():
    """Demo CDP connection to Chrome."""
    load_dotenv()

    cdp_url = os.getenv("CDP_URL", "http://localhost:9222")
    print(f"Connecting to Chrome CDP at: {cdp_url}")

    browser_manager = BrowserManager()

    try:
        await browser_manager.connect()
        print("Connected to Chrome successfully!")

        page = await browser_manager.get_page()
        print(f"Current URL: {await browser_manager.get_current_url()}")

        print("\nNavigating to Ozon...")
        await page.goto("https://www.ozon.ru")
        await page.wait_for_load_state("networkidle")
        print(f"Navigated to: {await browser_manager.get_current_url()}")

        print("\nWaiting 2 seconds...")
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
