#!/usr/bin/env python3
"""
Debug version of Camoufox scrapers with screenshots
"""

import sys
import json
import time
from camoufox.sync_api import Camoufox

def debug_bigbasket(query):
    """Debug BigBasket scraper with screenshot"""
    try:
        with Camoufox(headless=True) as browser:
            page = browser.new_page()
            
            url = f'https://www.bigbasket.com/ps/?q={query}'
            print(f"Navigating to: {url}", file=sys.stderr)
            page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            time.sleep(10)
            page.evaluate('window.scrollTo(0, document.body.scrollHeight / 2)')
            time.sleep(3)
            
            # Take screenshot
            page.screenshot(path='bb_camoufox_debug.png', full_page=True)
            print("Screenshot saved: bb_camoufox_debug.png", file=sys.stderr)
            
            # Get page HTML
            html = page.content()
            with open('bb_camoufox_debug.html', 'w') as f:
                f.write(html)
            print("HTML saved: bb_camoufox_debug.html", file=sys.stderr)
            
            # Try multiple selectors
            selectors = [
                'div[class*="product-card"]',
                'li[class*="product-item"]',
                'div[class*="SKUDeck"]',
                'div[class*="Product"]',
                'article',
                'div[data-testid*="product"]'
            ]
            
            for sel in selectors:
                count = page.evaluate(f'document.querySelectorAll("{sel}").length')
                print(f"Selector '{sel}': {count} elements", file=sys.stderr)
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)

def debug_swiggy(query):
    """Debug Swiggy scraper with screenshot"""
    try:
        with Camoufox(headless=True, geoip=True) as browser:
            context = browser.new_context(
                geolocation={'latitude': 12.9716, 'longitude': 77.5946},
                permissions=['geolocation']
            )
            page = context.new_page()
            
            url = f'https://www.swiggy.com/instamart/search?query={query}'
            print(f"Navigating to: {url}", file=sys.stderr)
            page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            time.sleep(12)
            page.evaluate('window.scrollTo(0, 500)')
            time.sleep(3)
            
            # Take screenshot
            page.screenshot(path='swiggy_camoufox_debug.png', full_page=True)
            print("Screenshot saved: swiggy_camoufox_debug.png", file=sys.stderr)
            
            # Get page HTML
            html = page.content()
            with open('swiggy_camoufox_debug.html', 'w') as f:
                f.write(html)
            print("HTML saved: swiggy_camoufox_debug.html", file=sys.stderr)
            
            # Try multiple selectors
            selectors = [
                'div[data-testid="item-card"]',
                'div[class*="item-card"]',
                'div[class*="ItemCard"]',
                'div[class*="product"]',
                'article'
            ]
            
            for sel in selectors:
                count = page.evaluate(f'document.querySelectorAll("{sel}").length')
                print(f"Selector '{sel}': {count} elements", file=sys.stderr)
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python debug_camoufox.py <platform> <query>")
        sys.exit(1)
    
    platform = sys.argv[1]
    query = sys.argv[2]
    
    if platform == "bigbasket":
        debug_bigbasket(query)
    elif platform == "swiggy":
        debug_swiggy(query)
