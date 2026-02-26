"""Ozon competitor collection via Selenium (standalone script wrapper)."""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from typing import List, Dict, Any
from urllib.parse import quote
import time


def extract_seller_from_product(driver: webdriver.Chrome, product_url: str) -> Dict[str, Any]:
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

    # Check if page loaded correctly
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
        return seller_info

    # Extract SKU from URL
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
        return seller_info

    # Find seller information
    seller_data = driver.execute_script("""
        // First check if sold by Ozon (no seller link)
        const bodyText = document.body.textContent || '';
        const soldByOzonPatterns = [
            /Продается\\s+Ozon/i,
            /Ozon\\s+товар/i,
            /Продавец:\\s*Ozon/i
        ];

        for (let pattern of soldByOzonPatterns) {
            if (pattern.test(bodyText)) {
                return { name: 'Ozon', found: true, href: null };
            }
        }

        // Try to find seller links
        const sellerLinks = Array.from(document.querySelectorAll('a[href*="/seller/"]'));

        for (let link of sellerLinks) {
            const linkText = (link.textContent || '').trim();
            if (linkText && linkText.length >= 2 && linkText.length < 100) {
                if (!/^[\\d\\s]+$/.test(linkText) && !/^[\\W_]+$/.test(linkText)) {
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

        if (sellerLinks.length > 0) {
            const firstLink = sellerLinks[0];
            const urlMatch = firstLink.href.match(/\\/seller\\/([^/?]+)/);
            if (urlMatch && urlMatch[1]) {
                const sellerId = urlMatch[1];
                return { name: sellerId, found: true, href: firstLink.href };
            }
        }

        return { name: null, found: false };
    """)

    if seller_data.get('found'):
        seller_info['name'] = seller_data['name']
        if seller_data.get('href'):
            if '/seller/' in seller_data['href']:
                seller_id = seller_data['href'].split('/seller/')[1].split('?')[0].split('/')[0]
                seller_info['seller_id'] = seller_id
        # For Ozon products, use 'Ozon' as seller_id
        elif seller_data['name'] == 'Ozon':
            seller_info['seller_id'] = 'OZON'
        seller_info['valid'] = True

    return seller_info


def find_unique_sellers(
    driver: webdriver.Chrome,
    category: str,
    max_sellers: int = 3,
    max_products: int = 100
) -> List[Dict[str, Any]]:
    """
    Find unique sellers from Ozon search results.

    Args:
        driver: Selenium WebDriver instance
        category: Category to search
        max_sellers: Maximum number of unique sellers to find
        max_products: Maximum number of products to check (default: 100)

    Returns:
        List of unique seller dictionaries
    """
    unique_sellers = {}
    products_checked = 0

    # Navigate to search page with URL encoding
    search_url = f"https://www.ozon.ru/search/?text={quote(category)}"
    driver.get(search_url)
    time.sleep(5)

    # Get product URLs - increased limit to find more unique sellers
    product_urls = driver.execute_script(f"""
        const cards = document.querySelectorAll('[data-widget="tileGridDesktop"] a[href*="/product/"]');
        return Array.from(cards).map(a => a.href).slice(0, {max_products});
    """)

    if not product_urls:
        return []

    print(f"    → Found {len(product_urls)} product URLs to check")

    # Iterate through products
    duplicate_count = 0
    invalid_count = 0

    for i, product_url in enumerate(product_urls):
        products_checked += 1

        # Log progress every 10 products
        if products_checked % 10 == 0:
            print(f"    → Checked {products_checked}/{len(product_urls)} products, found {len(unique_sellers)} unique sellers")

        seller_info = extract_seller_from_product(driver, product_url)

        # Use seller_id or name as unique key (for Ozon products without seller_id)
        seller_key = seller_info.get('seller_id') or seller_info.get('name')

        if not seller_key or not seller_info.get('valid'):
            invalid_count += 1
            continue

        # Check if unique
        if seller_key not in unique_sellers:
            unique_sellers[seller_key] = seller_info
            print(f"    → [{len(unique_sellers)}/{max_sellers}] Found unique seller: {seller_info.get('name', 'N/A')} (SKU: {seller_info.get('sku', 'N/A')})")
        else:
            duplicate_count += 1

        if len(unique_sellers) >= max_sellers:
            print(f"    → Found {max_sellers} unique sellers after checking {products_checked} products")
            break

    print(f"    → Total checked: {products_checked} products, {len(unique_sellers)} unique sellers, {duplicate_count} duplicates, {invalid_count} invalid")
    return list(unique_sellers.values())
