#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract seller information from Ozon product page."""

import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time
import json

def extract_seller_info(driver, product_url):
    """Extract seller information from Ozon product page."""
    driver.get(product_url)
    time.sleep(5)

    seller_info = {
        'url': product_url,
        'name': None,
        'seller_id': None,
        'rating': None,
        'orders': None,
        'is_official_store': False
    }

    # Find seller link
    seller_links = driver.execute_script("""
        const links = Array.from(document.querySelectorAll('a[href*="/seller/"]'));
        return links.map(link => ({
            href: link.href,
            text: link.textContent.trim()
        }));
    """)

    if seller_links:
        seller_link = seller_links[0]
        seller_info['seller_url'] = seller_link['href']
        seller_info['name'] = seller_link['text']

        # Extract seller ID from URL
        if '/seller/' in seller_link['href']:
            seller_id = seller_link['href'].split('/seller/')[1].split('?')[0].split('/')[0]
            seller_info['seller_id'] = seller_id

        # Look for rating and orders near seller name
        page_text = driver.execute_script("""
            const sellerElement = document.querySelector('a[href*="/seller/"]');
            if (!sellerElement) return '';

            let parent = sellerElement.parentElement;
            let text = '';

            for (let i = 0; i < 5; i++) {
                if (!parent) break;
                text = parent.textContent || '';
                if (text.includes('★') || text.includes('Продавец')) break;
                parent = parent.parentElement;
            }

            return text;
        """)

        if '★' in page_text:
            try:
                rating = page_text.split('★')[1].strip().split()[0]
                seller_info['rating'] = float(rating.replace(',', '.'))
            except:
                pass

    return seller_info

def main():
    print("[*] Connecting to Chrome CDP...")
    options = Options()
    options.add_experimental_option('debuggerAddress', 'localhost:9222')
    driver = webdriver.Chrome(options=options)
    print("[OK] Connected\n")

    try:
        # Test with current page
        print(f"[*] Current URL: {driver.current_url}\n")

        if '/product/' in driver.current_url:
            product_url = driver.current_url
        else:
            product_url = input("Enter Ozon product URL: ")

        seller_info = extract_seller_info(driver, product_url)

        print("\n[SELLER INFORMATION]")
        print("="*50)
        print(f"Name: {seller_info['name']}")
        print(f" Seller ID: {seller_info['seller_id']}")
        print(f"Rating: {seller_info['rating']}")
        print(f"Orders: {seller_info['orders']}")
        print(f"Official Store: {seller_info['is_official_store']}")

        # Save to JSON
        with open('seller_info.json', 'w', encoding='utf-8') as f:
            json.dump(seller_info, f, ensure_ascii=False, indent=2)

        print("\n[OK] Saved to seller_info.json")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
