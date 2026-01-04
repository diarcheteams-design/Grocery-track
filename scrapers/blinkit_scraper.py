
import asyncio
from playwright.async_api import Browser
from typing import List, Dict
import re

async def scrape_blinkit(browser: Browser, query: str, lat: float, lng: float) -> List[Dict]:
    """
    Scrapes Blinkit for a given query and location.

    Args:
        browser: A Playwright Browser instance.
        query: The product search query.
        lat: Latitude of the user's location.
        lng: Longitude of the user's location.

    Returns:
        A list of dictionaries, where each dictionary represents a found product.
    """
    products = []
    context = None
    try:
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.110 Safari/537.36"
        )
        
        # Set location cookies as per the specification
        await context.add_cookies([
            {'name': 'gr_1_lat', 'value': str(lat), 'domain': '.blinkit.com', 'path': '/'},
            {'name': 'gr_1_lon', 'value': str(lng), 'domain': '.blinkit.com', 'path': '/'}
        ])
        
        page = await context.new_page()
        
        # Navigate to the search URL
        search_url = f"https://blinkit.com/s/?q={query}"
        await page.goto(search_url, wait_until='domcontentloaded', timeout=20000)
        
        # Wait for product cards to be visible
        await page.wait_for_selector('[data-test-id="product-card"]', timeout=10000)
        
        product_elements = await page.query_selector_all('[data-test-id="product-card"]')
        
        for element in product_elements[:10]:  # Limit to 10 products for now
            try:
                title_el = await element.query_selector('.variant-title')
                title = await title_el.inner_text() if title_el else "N/A"

                price_el = await element.query_selector('.price')
                price_text = await price_el.inner_text() if price_el else "0"
                
                # Extract float from price string like "₹100"
                price_match = re.search(r'(\d+\.?\d*)', price_text)
                price = float(price_match.group(1)) if price_match else 0.0

                image_el = await element.query_selector('.product-image__image')
                image_url = await image_el.get_attribute('src') if image_el else ""

                products.append({
                    "title": title.strip(),
                    "price": price,
                    "mrp": price, # Placeholder, Blinkit often doesn't show MRP clearly here
                    "platform": "blinkit",
                    "image": image_url,
                    "unit": "N/A" # Placeholder
                })
            except Exception as e:
                print(f"Error parsing a Blinkit product card: {e}")

        return products
    except Exception as e:
        print(f"Error scraping Blinkit: {e}")
        return []
    finally:
        if context:
            await context.close()

