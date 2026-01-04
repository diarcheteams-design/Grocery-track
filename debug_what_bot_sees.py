#!/usr/bin/env python3
"""
Debug version - saves screenshots and HTML to show what the bot sees
"""

import sys
import json
import time
from camoufox.sync_api import Camoufox

def debug_bigbasket(query, lat, lng, city="Bangalore"):
    """Debug BigBasket scraper - saves screenshots at each step"""
    
    try:
        print(f"[DEBUG] Starting BigBasket debug for query: {query}", file=sys.stderr)
        
        with Camoufox(headless=False) as browser:  # Non-headless so you can see it
            page = browser.new_page()
            
            # Step 1: Homepage
            print(f"[DEBUG] Step 1: Loading homepage...", file=sys.stderr)
            page.goto('https://www.bigbasket.com/', wait_until='domcontentloaded', timeout=30000)
            time.sleep(5)
            page.screenshot(path='debug_step1_homepage.png', full_page=True)
            with open('debug_step1_homepage.html', 'w') as f:
                f.write(page.content())
            print(f"[DEBUG] Step 1: Saved screenshot and HTML", file=sys.stderr)
            
            # Step 2: Search page
            url = f'https://www.bigbasket.com/ps/?q={query}'
            print(f"[DEBUG] Step 2: Loading search page: {url}", file=sys.stderr)
            page.goto(url, wait_until='domcontentloaded', timeout=30000)
            time.sleep(10)
            page.screenshot(path='debug_step2_search_initial.png', full_page=True)
            with open('debug_step2_search_initial.html', 'w') as f:
                f.write(page.content())
            print(f"[DEBUG] Step 2: Saved screenshot and HTML", file=sys.stderr)
            
            # Step 3: After scrolling
            print(f"[DEBUG] Step 3: Scrolling...", file=sys.stderr)
            page.evaluate('window.scrollTo(0, 500)')
            time.sleep(3)
            page.screenshot(path='debug_step3_after_scroll.png', full_page=True)
            print(f"[DEBUG] Step 3: Saved screenshot", file=sys.stderr)
            
            # Step 4: Check what elements exist
            print(f"[DEBUG] Step 4: Analyzing page elements...", file=sys.stderr)
            element_info = page.evaluate('''() => {
                const info = {
                    title: document.title,
                    bodyText: document.body.innerText.substring(0, 500),
                    elementCounts: {},
                    sampleElements: []
                };
                
                // Count different element types
                const selectors = [
                    'div[class*="product"]',
                    'li[class*="product"]',
                    'div[class*="SKUDeck"]',
                    'div[class*="Product"]',
                    'article',
                    'a[href*="/pd/"]',
                    'img',
                    'button',
                    'input'
                ];
                
                selectors.forEach(sel => {
                    const elements = document.querySelectorAll(sel);
                    info.elementCounts[sel] = elements.length;
                    
                    // Get sample of first element
                    if (elements.length > 0) {
                        const first = elements[0];
                        info.sampleElements.push({
                            selector: sel,
                            className: first.className,
                            text: first.innerText ? first.innerText.substring(0, 100) : '',
                            html: first.outerHTML.substring(0, 200)
                        });
                    }
                });
                
                // Check for error messages
                const errorKeywords = ['error', 'wrong', 'location', 'select', 'choose', 'unavailable'];
                errorKeywords.forEach(keyword => {
                    if (document.body.innerText.toLowerCase().includes(keyword)) {
                        info[`contains_${keyword}`] = true;
                    }
                });
                
                return info;
            }''')
            
            print(f"\n[DEBUG] ===== PAGE ANALYSIS =====", file=sys.stderr)
            print(f"[DEBUG] Page Title: {element_info.get('title', 'N/A')}", file=sys.stderr)
            print(f"[DEBUG] Body Text Preview: {element_info.get('bodyText', 'N/A')[:200]}", file=sys.stderr)
            print(f"\n[DEBUG] Element Counts:", file=sys.stderr)
            for selector, count in element_info.get('elementCounts', {}).items():
                print(f"[DEBUG]   {selector}: {count}", file=sys.stderr)
            
            print(f"\n[DEBUG] Sample Elements:", file=sys.stderr)
            for sample in element_info.get('sampleElements', [])[:3]:
                print(f"[DEBUG]   Selector: {sample['selector']}", file=sys.stderr)
                print(f"[DEBUG]   Class: {sample['className']}", file=sys.stderr)
                print(f"[DEBUG]   Text: {sample['text'][:50]}...", file=sys.stderr)
                print(f"[DEBUG]   HTML: {sample['html'][:100]}...", file=sys.stderr)
                print(f"[DEBUG]   ---", file=sys.stderr)
            
            print(f"\n[DEBUG] Error Keywords Found:", file=sys.stderr)
            for key, value in element_info.items():
                if key.startswith('contains_') and value:
                    print(f"[DEBUG]   {key}: {value}", file=sys.stderr)
            
            print(f"\n[DEBUG] ===== END ANALYSIS =====\n", file=sys.stderr)
            
            # Save full analysis to file
            with open('debug_analysis.json', 'w') as f:
                json.dump(element_info, f, indent=2)
            print(f"[DEBUG] Saved analysis to debug_analysis.json", file=sys.stderr)
            
            # Keep browser open for manual inspection
            print(f"\n[DEBUG] Browser will stay open for 30 seconds for manual inspection...", file=sys.stderr)
            time.sleep(30)
            
    except Exception as e:
        print(f"[DEBUG] Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
    
    return []

if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "milk"
    lat = float(sys.argv[2]) if len(sys.argv) > 2 else 28.4595
    lng = float(sys.argv[3]) if len(sys.argv) > 3 else 77.0266
    city = sys.argv[4] if len(sys.argv) > 4 else "Gurugram"
    
    debug_bigbasket(query, lat, lng, city)
    print(json.dumps([]))
