#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Find 3 unique sellers from Ozon search results."""

import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time
import json

def extract_seller_from_product(driver, product_url):
    """Extract seller SKU and ID from product page."""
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
    # Only check for explicit error page, not normal product pages
    page_error = driver.execute_script("""
        const title = document.title || '';
        const bodyText = document.body.textContent || '';
        // Check for explicit error title
        if (title.includes('Ошибка') || title.includes('Error')) {
            return true;
        }
        // Check for specific error messages (not just "error" word anywhere)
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
        // Extract SKU from URL pattern: /product/...-{SKU}/ or /product/...-{SKU}?params
        // The SKU is the last number sequence before '/' or '?' after the final hyphen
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
        // Find all seller links
        const sellerLinks = Array.from(document.querySelectorAll('a[href*="/seller/"]'));

        // Try to find a seller link with non-empty text
        for (let link of sellerLinks) {
            const linkText = (link.textContent || '').trim();
            // Filter out empty text and very short text (less than 2 chars)
            if (linkText && linkText.length >= 2 && linkText.length < 100) {
                // Skip links that are just numbers or contain only special chars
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
            // Extract seller ID from URL
            const urlMatch = firstLink.href.match(/\\/seller\\/([^/?]+)/);
            if (urlMatch && urlMatch[1]) {
                const sellerId = urlMatch[1];
                // Try to find seller name near the link (in parent/sibling elements)
                let parent = firstLink.parentElement;
                if (parent) {
                    const siblings = Array.from(parent.children);
                    for (let sibling of siblings) {
                        const text = (sibling.textContent || '').trim();
                        if (text && text.length >= 2 && text.length < 50 &&
                            text !== sellerId &&
                            !/^[\\d\\.]+$/.test(text) &&
                            sibling !== firstLink) {
                            // Clean up the text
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
                // Return with seller ID even if no name found
                return { name: sellerId, found: true, href: firstLink.href };
            }
        }

        return { name: null, found: false };
    """)

    if seller_data.get('found'):
        seller_info['name'] = seller_data['name']
        print(f"    ✓ Found seller: {seller_info['name']}")

        # Extract seller ID from href if available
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

def main():
    print("[*] Connecting to Chrome CDP...")
    options = Options()
    options.add_experimental_option('debuggerAddress', 'localhost:9222')
    driver = webdriver.Chrome(options=options)
    print("[OK] Connected\n")

    try:
        print("="*60)
        print("OZON UNIQUE SELLERS FINDER")
        print("="*60)

        # If current page is search, get product URLs from it
        current_url = driver.current_url
        print(f"[*] Current browser URL: {current_url}")

        if 'search' in current_url.lower() or 'category' in current_url.lower():
            print("[*] Getting products from current page...\n")

            product_urls = driver.execute_script("""
                const cards = document.querySelectorAll('[data-widget="tileGridDesktop"] a[href*="/product/"]');
                return Array.from(cards).map(a => a.href).slice(0, 20);
            """)

            if not product_urls:
                product_urls = driver.execute_script("""
                    const links = Array.from(document.querySelectorAll('a[href*="/product/"]'));
                    const uniqueUrls = [...new Set(links.map(a => a.href))];
                    return uniqueUrls.slice(0, 20);
                """)

            print(f"[*] Found {len(product_urls)} product URLs")

        else:
            print("[*] Current page is not a search page")
            print("[*] Navigating to a search page...")
            driver.get("https://www.ozon.ru/search/?text=кабель")
            time.sleep(5)
            print("[*] Getting products from search page...\n")

            product_urls = driver.execute_script("""
                const cards = document.querySelectorAll('[data-widget="tileGridDesktop"] a[href*="/product/"]');
                return Array.from(cards).map(a => a.href).slice(0, 20);
            """)

            if not product_urls:
                product_urls = driver.execute_script("""
                    const links = Array.from(document.querySelectorAll('a[href*="/product/"]'));
                    const uniqueUrls = [...new Set(links.map(a => a.href))];
                    return uniqueUrls.slice(0, 20);
                """)

            print(f"[*] Found {len(product_urls)} product URLs")

        # Iterate through products
        unique_sellers = {}
        products_checked = 0
        invalid_count = 0

        for i, product_url in enumerate(product_urls):
            products_checked += 1
            print(f"\n[Product {products_checked}/{len(product_urls)}] {product_url[:80]}...")

            seller_info = extract_seller_from_product(driver, product_url)

            if not seller_info['valid']:
                invalid_count += 1
                if invalid_count >= 10:
                    print(f"\n[*] Too many invalid products ({invalid_count}), stopping...")
                    break
                continue

            print(f"    SKU: {seller_info['sku']}")
            print(f"    Seller: {seller_info['name']}")
            print(f"    Seller ID: {seller_info['seller_id']}")

            # Check if seller is unique
            if seller_info['seller_id'] and seller_info['seller_id'] not in unique_sellers:
                unique_sellers[seller_info['seller_id']] = seller_info
                print(f"    ✓ Added to unique sellers ({len(unique_sellers)}/3)")
            else:
                print(f"    - Duplicate seller, skipping")

            # Stop when we have 3 unique sellers
            if len(unique_sellers) >= 3:
                print(f"\n[OK] Found {len(unique_sellers)} unique sellers!")
                break

        # Save results
        unique_sellers_list = list(unique_sellers.values())

        with open('unique_sellers.json', 'w', encoding='utf-8') as f:
            json.dump(unique_sellers_list, f, ensure_ascii=False, indent=2)

        print(f"\n[OK] Saved {len(unique_sellers_list)} unique sellers to unique_sellers.json")

        print("\n" + "="*60)
        print("RESULTS")
        print("="*60)
        for i, seller in enumerate(unique_sellers_list, 1):
            print(f"\n{i}. {seller['name']}")
            print(f"   Seller ID: {seller['seller_id']}")
            print(f"   SKU: {seller['sku']}")

        if not unique_sellers_list:
            print("\n[WARNING] No unique sellers found!")
            print("[INFO] Try a different search/category page with more third-party sellers")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
