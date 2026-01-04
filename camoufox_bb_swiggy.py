#!/usr/bin/env python3
"""
Camoufox scrapers with CORRECT selectors (discovered from debug analysis)
"""

import sys
import json
import time
from camoufox.sync_api import Camoufox

def scrape_bigbasket(query, lat, lng, city="Bangalore", limit=20):
    """Scrape BigBasket using CORRECT SKUDeck selector"""
    results = []
    
    try:
        with Camoufox(headless=True) as browser:
            page = browser.new_page()
            
            # Navigate directly to search page
            url = f'https://www.bigbasket.com/ps/?q={query}'
            print(f"[BigBasket] Navigating to: {url}", file=sys.stderr)
            page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            # Wait for products to load
            time.sleep(10)
            page.evaluate('window.scrollTo(0, 500)')
            time.sleep(3)
            
            # Extract products using CORRECT selector
            products = page.evaluate('''(limit) => {
                const items = [];
                
                // Use the CORRECT selector that we know works: div[class*="SKUDeck"]
                const cards = document.querySelectorAll('div[class*="SKUDeck"]');
                console.log(`Found ${cards.length} SKUDeck cards`);
                
                for (let i = 0; i < Math.min(cards.length, limit); i++) {
                    const card = cards[i];
                    
                    // Extract all text from the card
                    const fullText = card.innerText;
                    const lines = fullText.split('\\n').map(l => l.trim()).filter(l => l);
                    
                    // Parse the structure: Brand, Name, Unit, Price, Button
                    let name = '';
                    let price = 0;
                    let unit = '';
                    
                    // Find price line (starts with ₹)
                    const priceIndex = lines.findIndex(l => l.startsWith('₹'));
                    if (priceIndex !== -1) {
                        price = parseFloat(lines[priceIndex].replace(/[^\\d.]/g, '')) || 0;
                        
                        // Name is usually 1-2 lines before price
                        if (priceIndex >= 2) {
                            name = lines[priceIndex - 2] + ' ' + lines[priceIndex - 1];
                        } else if (priceIndex >= 1) {
                            name = lines[priceIndex - 1];
                        }
                        
                        // Unit is usually the line right before price
                        if (priceIndex >= 1) {
                            const potentialUnit = lines[priceIndex - 1];
                            // Check if it looks like a unit (contains ml, kg, g, l, pack, etc.)
                            if (/\\d+\\s*(ml|kg|g|l|pack|pouch|bottle)/i.test(potentialUnit)) {
                                unit = potentialUnit;
                                // If we used this as unit, name is one line earlier
                                if (priceIndex >= 2) {
                                    name = lines[priceIndex - 2];
                                }
                            }
                        }
                    }
                    
                    // Get image
                    const imgEl = card.querySelector('img');
                    const image = imgEl ? (imgEl.src || imgEl.getAttribute('data-src') || '') : '';
                    
                    // Get URL
                    const linkEl = card.querySelector('a[href*="/pd/"]');
                    const productUrl = linkEl ? linkEl.href : '';
                    
                    if (name && price > 0) {
                        items.push({
                            platform: 'bigbasket',
                            name: name.trim(),
                            price: price,
                            originalPrice: price,
                            unit: unit.trim(),
                            image: image,
                            url: productUrl,
                            available: true
                        });
                    }
                }
                
                console.log(`Extracted ${items.length} products`);
                return items;
            }''', limit)
            
            results = products
            print(f"[BigBasket] Successfully extracted {len(results)} products", file=sys.stderr)
            
    except Exception as e:
        print(f"[BigBasket] Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
    
    return results

def scrape_swiggy_instamart(query, lat, lng, city="Bangalore", limit=20):
    """Scrape Swiggy Instamart"""
    results = []
    
    try:
        with Camoufox(headless=True, geoip=True) as browser:
            context = browser.new_context(
                geolocation={'latitude': lat, 'longitude': lng},
                permissions=['geolocation']
            )
            page = context.new_page()
            
            url = f'https://www.swiggy.com/instamart/search?query={query}'
            print(f"[Instamart] Navigating to: {url}", file=sys.stderr)
            page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            time.sleep(12)
            page.evaluate('window.scrollTo(0, 500)')
            time.sleep(3)
            
            # Extract products
            products = page.evaluate('''(limit) => {
                const items = [];
                const selectors = [
                    '[data-testid*="item"]',
                    '[class*="item-card"]',
                    '[class*="ItemCard"]'
                ];
                
                let cards = [];
                for (const sel of selectors) {
                    cards = document.querySelectorAll(sel);
                    if (cards.length > 0) {
                        console.log(`Found ${cards.length} cards with selector: ${sel}`);
                        break;
                    }
                }
                
                for (let i = 0; i < Math.min(cards.length, limit); i++) {
                    const card = cards[i];
                    const fullText = card.innerText;
                    const lines = fullText.split('\\n').map(l => l.trim()).filter(l => l);
                    
                    let name = '';
                    let price = 0;
                    let unit = '';
                    
                    // Find price line
                    const priceIndex = lines.findIndex(l => l.startsWith('₹'));
                    if (priceIndex !== -1) {
                        price = parseFloat(lines[priceIndex].replace(/[^\\d.]/g, '')) || 0;
                        if (priceIndex >= 1) {
                            name = lines[priceIndex - 1];
                        }
                    }
                    
                    // Get image
                    const imgEl = card.querySelector('img');
                    const image = imgEl ? (imgEl.src || imgEl.getAttribute('data-src') || '') : '';
                    
                    if (name && price > 0) {
                        items.push({
                            platform: 'instamart',
                            name: name,
                            price: price,
                            originalPrice: price,
                            unit: unit,
                            image: image,
                            available: true
                        });
                    }
                }
                
                console.log(`Extracted ${items.length} products`);
                return items;
            }''', limit)
            
            results = products
            print(f"[Instamart] Successfully extracted {len(results)} products", file=sys.stderr)
            
    except Exception as e:
        print(f"[Instamart] Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
    
    return results

if __name__ == "__main__":
    if len(sys.argv) < 5:
        print(json.dumps({"error": "Usage: python camoufox_bb_swiggy.py <platform> <query> <lat> <lng> [city]"}))
        sys.exit(1)
    
    platform = sys.argv[1]
    query = sys.argv[2]
    lat = float(sys.argv[3])
    lng = float(sys.argv[4])
    city = sys.argv[5] if len(sys.argv) > 5 else "Bangalore"
    
    if platform == "bigbasket":
        results = scrape_bigbasket(query, lat, lng, city)
    elif platform == "swiggy":
        results = scrape_swiggy_instamart(query, lat, lng, city)
    else:
        results = []
    
    print(json.dumps(results))
