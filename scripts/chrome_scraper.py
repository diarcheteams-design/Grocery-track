
import sys
import json
import time
from playwright.sync_api import sync_playwright

def scrape_platform(platform, query):
    results = []
    
    with sync_playwright() as p:
        # Launch headful so user can see it and bypass simple bot detection
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        # Capture JSON responses
        def handle_response(response):
            try:
                url = response.url()
                # Broaden filter: identify any JSON response from these domains
                if "bigbasket.com" in url or "swiggy.com" in url:
                    if "product" in url.lower() or "search" in url.lower() or "list" in url.lower():
                        if response.status == 200:
                            try:
                                data = response.json()
                                if data:
                                    print(f"[*] Captured JSON from {url[:50]}...")
                                    print(json.dumps({"url": url, "data": data}))
                                    sys.stdout.flush()
                            except:
                                pass
            except:
                pass

        page.on("response", handle_response)

        if platform == "swiggy":
            print("[*] Navigating to Instamart...")
            page.goto("https://www.swiggy.com/instamart", wait_until="domcontentloaded")
            time.sleep(5) 
            
            try:
                page.click('div[class*="Search"], input[placeholder*="Search"]', timeout=5000)
                time.sleep(2)
                page.keyboard.type(query, delay=100)
                page.keyboard.press("Enter")
            except:
                page.goto(f"https://www.swiggy.com/instamart/search?query={query}", wait_until="domcontentloaded")
            
        elif platform == "bigbasket":
            print("[*] Navigating to BigBasket...")
            page.goto(f"https://www.bigbasket.com/ps/?q={query}", wait_until="domcontentloaded")
            time.sleep(5)
            page.mouse.wheel(0, 1000)
            time.sleep(2)

        # Wait for the data to load and be captured
        print("[*] Waiting for network traffic...")
        time.sleep(15) 
        
        browser.close()

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 chrome_scraper.py <platform> <query>")
    else:
        scrape_platform(sys.argv[1], sys.argv[2])
