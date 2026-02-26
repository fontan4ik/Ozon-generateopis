"""
Ozon + MPStats Selenium Orchestrator

Simple automation script that:
1. Finds unique sellers from Ozon search
2. Extracts their SKUs
3. Runs MPStats analysis
4. Downloads results

Usage:
    python -m src.simple_orchestrator
    python -m src.simple_orchestrator --search-url <ozon_search_url>
"""

import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

# Add src to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.modules.mpstats_selenium import MpstatsSeleniumAutomation


def extract_seller_from_product(driver, product_url: str) -> Dict[str, Any]:
    """Extract seller SKU and ID from product page."""
    import time
    driver.get(product_url)
    time.sleep(3)

    seller_info = {
        'url': product_url,
        'name': None,
        'seller_id': None,
        'sku': None,
        'valid': False
    }

    # Check if page loaded correctly (no error message)
    page_error = driver.execute_script("""
        const title = document.title || '';
        const bodyText = document.body.textContent || '';
        if (title.includes('Ошибка') || title.includes('Error')) {
            return true;
        }
        if (bodyText.includes('Страница не найдена') || bodyText.includes('Покупок с таким артикулом не найдено')) {
            return true;
        }
        return false;
    """)

    if page_error:
        print(f"    ✗ Page error or product not found")
        return seller_info

    # Extract SKU from URL (always present in product URLs)
    sku_data = driver.execute_script("""
        const urlMatch = window.location.href.match(/-(\\d+)(?:[/?]|$)/);
        if (urlMatch && urlMatch[1]) {
            return urlMatch[1];
        }
        return null;
    """)

    if sku_data:
        seller_info['sku'] = sku_data
    else:
        print(f"    ✗ Could not extract SKU")
        return seller_info

    # Find seller information from seller links
    seller_data = driver.execute_script("""
        const sellerLinks = Array.from(document.querySelectorAll('a[href*="/seller/"]'));

        // Try to find a seller link with non-empty text
        for (let link of sellerLinks) {
            const linkText = (link.textContent || '').trim();
            if (linkText && linkText.length >= 2 && linkText.length < 100) {
                if (!/^[\\d\\s]+$/.test(linkText) && !/^[\\W_]+$/.test(linkText)) {
                    // Clean up the seller name by removing common button/action texts
                    let cleanName = linkText
                        .replace(/Перейти\\s*в\\s*магазин.*$/gi, '')
                        .replace(/Подписаться.*$/gi, '')
                        .replace(/О\\s*магазине.*$/gi, '')
                        .replace(/\\s+/g, ' ')
                        .trim();

                    if (cleanName && cleanName.length >= 2) {
                        return {
                            name: cleanName,
                            found: true,
                            href: link.href
                        };
                    }
                }
            }
        }

        // If no link with text found, check if we have any seller links at all
        if (sellerLinks.length > 0) {
            const firstLink = sellerLinks[0];
            const urlMatch = firstLink.href.match(/\\/seller\\/([^/?]+)/);
            if (urlMatch && urlMatch[1]) {
                const sellerId = urlMatch[1];
                let parent = firstLink.parentElement;
                if (parent) {
                    const siblings = Array.from(parent.children);
                    for (let sibling of siblings) {
                        const text = (sibling.textContent || '').trim();
                        if (text && text.length >= 2 && text.length < 50 &&
                            text !== sellerId &&
                            !/^[\\d\\.]+$/.test(text) &&
                            sibling !== firstLink) {
                            let cleanName = text
                                .replace(/Перейти\\s*в\\s*магазин.*$/gi, '')
                                .replace(/Подписаться.*$/gi, '')
                                .replace(/О\\s*магазине.*$/gi, '')
                                .replace(/\\s+/g, ' ')
                                .trim();

                            if (cleanName && cleanName.length >= 2) {
                                return { name: cleanName, found: true, href: firstLink.href };
                            }
                        }
                    }
                }
                return { name: sellerId, found: true, href: firstLink.href };
            }
        }

        return { name: null, found: false };
    """)

    if seller_data.get('found'):
        seller_info['name'] = seller_data['name']
        print(f"    ✓ Found seller: {seller_info['name']}")

        if seller_data.get('href'):
            if '/seller/' in seller_data['href']:
                seller_id = seller_data['href'].split('/seller/')[1].split('?')[0].split('/')[0]
                seller_info['seller_id'] = seller_id

        seller_info['valid'] = True
    else:
        print(f"    ✗ No seller information (product sold by Ozon directly)")
        seller_info['valid'] = False
        return seller_info

    return seller_info


def find_unique_sellers(driver, search_url: str = None, max_sellers: int = 3) -> List[Dict[str, Any]]:
    """Find unique sellers from Ozon search results."""
    print("\n" + "="*60)
    print("STEP 1: FIND UNIQUE SELLERS FROM OZON")
    print("="*60)

    unique_sellers = {}
    products_checked = 0

    # Navigate to search page
    if search_url:
        print(f"\n[*] Navigating to: {search_url}")
        driver.get(search_url)
        import time
        time.sleep(5)

    # Get product URLs
    print("\n[*] Getting products from page...")

    product_urls = driver.execute_script("""
        const cards = document.querySelectorAll('[data-widget="tileGridDesktop"] a[href*="/product/"]');
        return Array.from(cards).map(a => a.href).slice(0, 20);
    """)

    if not product_urls:
        print("[*] No products found, using predefined SKUs")
        product_urls = []
        predefined_skus = [1649892562, 174764170, 840964790]
        for sku in predefined_skus:
            product_urls.append(f"https://www.ozon.ru/product/?sku={sku}")

    print(f"[*] Found {len(product_urls)} product URLs")

    # Iterate through products
    for i, product_url in enumerate(product_urls):
        products_checked += 1
        print(f"\n[{products_checked}/{len(product_urls)}] Checking product...")

        seller_info = extract_seller_from_product(driver, product_url)

        print(f"    SKU: {seller_info['sku']}")
        print(f"    Seller: {seller_info['name']}")
        print(f"    Seller ID: {seller_info['seller_id']}")

        # Check if unique
        if seller_info['seller_id'] and seller_info['seller_id'] not in unique_sellers:
            unique_sellers[seller_info['seller_id']] = seller_info
            print(f"    ✓ Added ({len(unique_sellers)}/{max_sellers})")
        else:
            print(f"    - Duplicate, skipping")

        if len(unique_sellers) >= max_sellers:
            print(f"\n[OK] Found {len(unique_sellers)} unique sellers!")
            break

    # Save results
    unique_sellers_list = list(unique_sellers.values())

    output_file = Path('unique_sellers.json')
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(unique_sellers_list, f, ensure_ascii=False, indent=2)

    print(f"\n[OK] Saved to {output_file}")

    return unique_sellers_list


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Ozon + MPStats Selenium Automation Orchestrator"
    )
    parser.add_argument(
        "--search-url",
        type=str,
        help="Ozon search URL (default: use current browser page)"
    )
    parser.add_argument(
        "--max-sellers",
        type=int,
        default=3,
        help="Maximum number of unique sellers to find (default: 3)"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="c:\\AI\\Work1",
        help="Output directory for downloaded files (default: c:\\AI\\Work1)"
    )
    parser.add_argument(
        "--cdp-url",
        type=str,
        default="http://localhost:9222",
        help="Chrome CDP URL (default: http://localhost:9222)"
    )

    args = parser.parse_args()

    print("="*60)
    print("OZON + MPSTATS SELENIUM ORCHESTRATOR")
    print("="*60)
    print(f"CDP URL: {args.cdp_url}")
    print(f"Max sellers: {args.max_sellers}")
    print(f"Output dir: {args.output_dir}")

    try:
        # Initialize Selenium WebDriver
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options

        print(f"\n[*] Connecting to Chrome CDP at {args.cdp_url}...")
        options = Options()
        options.add_experimental_option('debuggerAddress', args.cdp_url.replace('http://', '').split(':')[0] + ':' + args.cdp_url.split(':')[-1])
        driver = webdriver.Chrome(options=options)
        print("[OK] Connected to Chrome\n")

        async def run_orchestration():
            # Use the driver directly

            # STEP 1: Find unique sellers
            if args.search_url:
                search_url = args.search_url
            else:
                print("\n[*] No search URL provided, using current page")
                search_url = driver.current_url
                print(f"[*] Current page: {search_url}")

            unique_sellers = find_unique_sellers(
                driver,
                search_url=search_url,
                max_sellers=args.max_sellers
            )

            if not unique_sellers:
                print("\n[ERROR] No unique sellers found!")
                return

            # Extract SKUs
            skus = [seller['sku'] for seller in unique_sellers if seller['sku']]
            print(f"\n[*] Extracted {len(skus)} SKUs: {skus}")

            # STEP 2: Run MPStats automation
            print("\n" + "="*60)
            print("STEP 2: MPSTATS ANALYSIS")
            print("="*60)

            output_dir = Path(args.output_dir)
            mpstats = MpstatsSeleniumAutomation(driver, output_dir)

            await mpstats.connect()

            result = await mpstats.run_analysis(
                skus=skus,
                enable_similar_products=True,
                enable_best_clusters=True
            )

            # SUMMARY
            print("\n" + "="*60)
            print("WORKFLOW COMPLETE")
            print("="*60)
            print(f"\n✓ Found {len(unique_sellers)} unique sellers:")
            for i, seller in enumerate(unique_sellers, 1):
                print(f"  {i}. {seller['name']} (ID: {seller['seller_id']}, SKU: {seller['sku']})")

            if result['success']:
                print(f"\n✓ MPStats report: {result['download_file']}")
            else:
                print(f"\n✗ Error: {result['error']}")

            print("\n[OK] All done!")

        # Run async
        import asyncio
        asyncio.run(run_orchestration())

    except KeyboardInterrupt:
        print("\n\n[*] Interrupted by user")
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
