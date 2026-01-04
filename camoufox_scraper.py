#!/usr/bin/env python3
"""
Camoufox Blinkit scraper helper

Requires:
  pip install camoufox[geoip]
  playwright install firefox

Usage:
"""
 
import sys
import json
import os
import time
from datetime import datetime
import sys
import json
import os
import time
from datetime import datetime

try:
    from camoufox.sync_api import Camoufox
except Exception as e:
    print("Camoufox not installed. Please run: pip install camoufox[geoip]", file=sys.stderr)
    raise


def _ensure_dir(path):
    try:
        os.makedirs(path, exist_ok=True)
    except Exception:
        pass


def scrape_with_camoufox(query, limit=10, headless=True, debug_dir='output/debug'):
    results = []
    timestamp = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
    debug_path = os.path.join(debug_dir, f'blinkit-{timestamp}')
    _ensure_dir(debug_path)

    with Camoufox(headless=headless) as browser:
        page = browser.new_page()
        url = f'https://blinkit.com/s/?q={query}'
        page.goto(url, wait_until='networkidle')

        # Give page some time to load additional JS
        time.sleep(2)

        # Try waiting for product selector, but be lenient
        try:
            page.wait_for_selector('[class*="Product"]', timeout=12000)
        except Exception:
            # Not fatal; we'll attempt additional scrolling and waits below
            pass

        # Scroll progressively to trigger lazy loading
        try:
            page.evaluate('''() => {
                window.scrollTo(0, 0);
            }''')
            time.sleep(1)
            page.evaluate('''() => { window.scrollTo(0, document.body.scrollHeight/3); }''')
            time.sleep(1.2)
            page.evaluate('''() => { window.scrollTo(0, document.body.scrollHeight/2); }''')
            time.sleep(1.2)
            page.evaluate('''() => { window.scrollTo(0, document.body.scrollHeight); }''')
            time.sleep(2)
        except Exception:
            pass

        # After scrolling, try to select product nodes with multiple fallbacks
        product_selector_candidates = [
            '[class*="Product"]',
            'div[class*="product"]',
            '[data-testid*="product"]',
            'article'
        ]

        products = []
        for sel in product_selector_candidates:
            try:
                page.wait_for_selector(sel, timeout=5000)
                # evaluate and extract
                js = '''(sel, limit) => {
                    const items = [];
                    const nodes = Array.from(document.querySelectorAll(sel));
                    for (let i = 0; i < Math.min(nodes.length, limit); i++) {
                        const el = nodes[i];
                        const nameEl = el.querySelector('[class*="name"], [class*="title"], h3, h4, a');
                        const priceEl = el.querySelector('[class*="price"], [class*="Price"], span');
                        const imgEl = el.querySelector('img');
                        const linkEl = el.querySelector('a');
                        const name = nameEl ? nameEl.textContent.trim() : '';
                        const price = priceEl ? priceEl.textContent.trim() : '';
                        const image = imgEl ? (imgEl.src || imgEl.getAttribute('data-src') || '') : '';
                        const url = linkEl ? (linkEl.href || '') : '';
                        if (name && price) {
                            items.push({ name, price, image, url });
                        }
                    }
                    return items;
                }'''

                found = page.evaluate(js, sel, limit)
                if found and len(found) > 0:
                    products = found
                    break
            except Exception:
                continue

        # If no products found, capture debug HTML and screenshot
        if not products:
            try:
                screenshot_path = os.path.join(debug_path, 'page.png')
                html_path = os.path.join(debug_path, 'page.html')
                page.screenshot(path=screenshot_path, full_page=True)
                with open(html_path, 'w', encoding='utf-8') as f:
                    f.write(page.content())
            except Exception as e:
                # ignore debug write errors
                pass

        for p in products:
            results.append({
                'productName': p.get('name', ''),
                'priceText': p.get('price', ''),
                'image': p.get('image', ''),
                'url': p.get('url', '')
            })

    return results
