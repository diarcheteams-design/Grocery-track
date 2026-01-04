import sys
import json
import time
import random
import undetected_chromedriver as uc
from selenium_stealth import stealth

def scrape_with_selenium(query, platform, city="Gurugram", pincode="122001"):
    options = uc.ChromeOptions()
    # options.add_argument('--headless') # Headless often breaks UD
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    # Try to use a specific driver version or just let uc handle it
    try:
        driver = uc.Chrome(options=options, headless=True, use_subprocess=True)
    except Exception as e:
        print(f"Driver init error: {e}", file=sys.stderr)
        return []

    # Apply stealth
    stealth(driver,
        languages=["en-US", "en"],
        vendor="Google Inc.",
        platform="Win32",
        webgl_vendor="Intel Inc.",
        renderer="Intel Iris OpenGL Engine",
        fix_hairline=True,
    )

    try:
        # Specific URL patterns
        if platform == 'bigbasket':
            url = f"https://www.bigbasket.com/ps/?q={query}"
        elif platform == 'instamart':
            url = f"https://www.swiggy.com/instamart/search?query={query}"
        else:
            url = f"https://www.google.com/search?q={platform}+{query}"

        driver.get(url)
        time.sleep(random.uniform(5, 8))

        # Human-like interaction
        driver.execute_script("window.scrollBy(0, 500);")
        time.sleep(2)

        # Extract from JS State
        products = []
        if platform == 'bigbasket':
            js_data = driver.execute_script("return window.__NEXT_DATA__;")
            if js_data:
                try:
                    props = js_data.get('props', {}).get('pageProps', {})
                    # Path might vary, being defensive
                    items = props.get('initialData', {}).get('tab_info', [{}])[0].get('product_info', {}).get('products', [])
                    if not items:
                        items = props.get('product_info', {}).get('products', [])
                    
                    for p in items:
                        products.append({
                            "platform": "bigbasket",
                            "name": p.get('p_desc'),
                            "price": float(p.get('sp', 0)),
                            "originalPrice": float(p.get('mrp', p.get('sp', 0))),
                            "unit": p.get('w', ''),
                            "image": p.get('p_img_url'),
                            "url": f"https://www.bigbasket.com/pd/{p.get('sku') or p.get('p_id')}",
                            "available": True
                        })
                except Exception as e:
                    print(f"Error parsing BB JS: {e}", file=sys.stderr)

        elif platform == 'instamart':
            js_data = driver.execute_script("return window.__PRELOADED_STATE__;")
            if js_data:
                try:
                    widgets = js_data.get('search', {}).get('results', {}).get('widgets', [])
                    for w in widgets:
                        if w.get('data'):
                            for item in w['data']:
                                products.append({
                                    "platform": "instamart",
                                    "name": item.get('name'),
                                    "price": item.get('variations', [{}])[0].get('price', 0) / 100,
                                    "unit": item.get('variations', [{}])[0].get('weight_or_volume', ''),
                                    "image": item.get('images', [None])[0],
                                    "url": f"https://www.swiggy.com/instamart/item/{item.get('id')}",
                                    "available": True
                                })
                except Exception as e:
                    print(f"Error parsing IM JS: {e}", file=sys.stderr)

        return products

    except Exception as e:
        print(f"Scrape error: {e}", file=sys.stderr)
        return []
    finally:
        try:
            driver.quit()
        except:
            pass

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(json.dumps([]))
        sys.exit(0)
    
    query = sys.argv[1]
    platform = sys.argv[2]
    city = sys.argv[3] if len(sys.argv) > 3 else "Gurugram"
    
    results = scrape_with_selenium(query, platform, city)
    print(json.dumps(results))
