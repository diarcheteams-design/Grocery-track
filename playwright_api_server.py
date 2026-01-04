from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import asyncio
from playwright.async_api import async_playwright
from typing import List, Dict, Optional
import re

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*']
)

class PlaywrightScraper:
    def __init__(self):
        self.browser = None

    async def initialize_browser(self):
        """Initialize the Playwright browser instance"""
        if not self.browser:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-accelerated-2d-canvas',
                    '--no-first-run',
                    '--no-zygote',
                    '--disable-gpu',
                    '--lang=en-US,en;q=0.9'
                ]
            )

    async def scrape_platform(self, query: str, platform: str) -> List[Dict]:
        """Scrape a single platform using Playwright"""
        await self.initialize_browser()
        
        # Define platform-specific URLs
        platform_urls = {
            'blinkit': f'https://blinkit.com/s/?q={query}',
            'zepto': f'https://www.zepto.com/search?query={query}',
            'bigbasket': f'https://www.bigbasket.com/ps/?q={query}',
            'instamart': f'https://www.swiggy.com/instamart/search?custom_back=true&query={query}'
        }
        
        if platform not in platform_urls:
            return []
        
        page = await self.browser.new_page()
        
        # Set user agent to mimic real browser
        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        
        try:
            # Navigate to the search page
            await page.goto(platform_urls[platform], wait_until="networkidle", timeout=30000)
            
            # Wait for products to load
            await page.wait_for_timeout(5000)
            
            # Platform-specific selectors
            if platform == 'blinkit':
                # Wait for product cards to load
                await page.wait_for_selector('[data-testid="product-card"]', timeout=10000)
                product_elements = await page.query_selector_all('[data-testid="product-card"]')
            elif platform == 'zepto':
                await page.wait_for_selector('[data-testid="product-card"]', timeout=10000)
                product_elements = await page.query_selector_all('[data-testid="product-card"]')
            elif platform == 'bigbasket':
                await page.wait_for_selector('.product', timeout=10000)
                product_elements = await page.query_selector_all('.product')
            elif platform == 'instamart':
                await page.wait_for_selector('[data-testid="product-card"]', timeout=10000)
                product_elements = await page.query_selector_all('[data-testid="product-card"]')
            else:
                product_elements = []
            
            products = []
            for element in product_elements[:5]:  # Limit to first 5 products
                try:
                    # Extract product details
                    name_element = await element.query_selector('.Product__ProductName, [data-testid="product-title"], .product-title, [data-testid="product-name"]')
                    name = await name_element.inner_text() if name_element else "Unknown Product"
                    
                    price_element = await element.query_selector('.Product__UpdatedPrice, [data-testid="product-price"], .discnt-price, [data-testid="product-price"]')
                    price_text = await price_element.inner_text() if price_element else "0"
                    
                    # Extract numeric price value
                    price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', '').replace('₹', '').replace('Rs.', '').strip())
                    price = float(price_match.group()) if price_match else 0.0
                    
                    # Extract image
                    image_element = await element.query_selector('img')
                    image_url = await image_element.get_attribute('src') if image_element else ''
                    
                    if name and price > 0:  # Only add if we have a name and price
                        product = {
                            'id': f"{platform}_{hash(name)}",
                            'name': name.strip(),
                            'price': price,
                            'originalPrice': price,  # Placeholder, would need to extract original price separately
                            'unit': 'unit',  # Placeholder
                            'image': image_url or 'https://via.placeholder.com/150x150',
                            'platform': platform,
                            'available': True,
                            'discount': '0%',  # Placeholder
                            'query': query
                        }
                        products.append(product)
                        
                except Exception as e:
                    print(f"Error extracting product: {e}")
                    continue
            
            return products
            
        except Exception as e:
            print(f"Error scraping {platform}: {e}")
            return []
        finally:
            await page.close()

    async def search_all_platforms(self, query: str) -> List[Dict]:
        """Search all platforms concurrently"""
        # Create tasks for concurrent execution
        tasks = [
            self.scrape_platform(query, 'blinkit'),
            self.scrape_platform(query, 'zepto'),
            self.scrape_platform(query, 'bigbasket'),
            self.scrape_platform(query, 'instamart')
        ]
        
        results = await asyncio.gather(*tasks)
        
        # Flatten results
        all_products = []
        for platform_products in results:
            all_products.extend(platform_products)
        
        return all_products

# Initialize the scraper
SCRAPER = PlaywrightScraper()

@app.get('/')
def read_root():
    return {'message': 'Fresh Picks Pantry Live API with Playwright is running!'}

@app.get('/api/search')
async def search_products(
    q: str = Query(..., min_length=1, description="Search query for products"),
    latitude: Optional[float] = Query(None, ge=-90, le=90, description="User's latitude"),
    longitude: Optional[float] = Query(None, ge=-180, le=180, description="User's longitude")
):
    """
    Search for products across all platforms in real-time using Playwright
    """
    if not q or len(q.strip()) == 0:
        return {'results': []}
    
    # Perform live scraping with Playwright
    products = await SCRAPER.search_all_platforms(q)
    
    return {
        "searchQuery": q,
        "location": {"lat": latitude, "lng": longitude} if latitude and longitude else None,
        "results": products
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000, log_level='info')