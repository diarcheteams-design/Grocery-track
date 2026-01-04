from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
import asyncio
import uuid
from datetime import datetime, timedelta
import json
import os
from playwright.async_api import async_playwright
import random

app = FastAPI(title="Fresh Picks Pantry - Real-time Proxy-based Price Comparison")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class SearchRequest(BaseModel):
    query: str
    latitude: float
    longitude: float
    city: Optional[str] = None

class SearchResult(BaseModel):
    id: Optional[int] = None
    platform: str
    product_name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    price: float
    mrp: Optional[float] = None
    unit: Optional[str] = None
    image_url: Optional[str] = None
    is_available: bool = True
    store_id: Optional[int] = None
    scraped_at: Optional[datetime] = None

class SearchResponse(BaseModel):
    session_id: str
    query: str
    results: List[SearchResult]
    location: Dict[str, float]
    timestamp: datetime

# In-memory storage (would use PostgreSQL in production)
search_sessions_db = {}
proxy_pool = []

# Initialize proxy pool with sample data
def initialize_proxy_pool():
    """Initialize proxy pool with sample proxies"""
    global proxy_pool
    proxy_pool = [
        {"id": 1, "ip": "proxy.delhi.resi", "port": 8080, "location": {"lat": 28.7041, "lon": 77.1025}, "country": "IN", "city": "Delhi"},
        {"id": 2, "ip": "proxy.mumbai.resi", "port": 8080, "location": {"lat": 19.0760, "lon": 72.8777}, "country": "IN", "city": "Mumbai"},
        {"id": 3, "ip": "proxy.bangalore.resi", "port": 8080, "location": {"lat": 12.9716, "lon": 77.5946}, "country": "IN", "city": "Bangalore"},
    ]

def get_nearest_proxy(user_lat: float, user_lon: float):
    """Get proxy nearest to user's location"""
    if not proxy_pool:
        return None
    
    # Calculate distance to each proxy
    def distance(proxy):
        p_lat = proxy['location']['lat']
        p_lon = proxy['location']['lon']
        return ((p_lat - user_lat)**2 + (p_lon - user_lon)**2)**0.5
    
    # Return closest proxy
    return min(proxy_pool, key=distance)

async def scrape_platform_real(platform: str, query: str, proxy_info: dict, latitude: float, longitude: float):
    """Scrape a specific platform using browser automation with location-specific proxy"""
    try:
        async with async_playwright() as p:
            # Launch browser with proxy configuration
            browser = await p.chromium.launch(
                headless=True,
                proxy={
                    "server": f"http://{proxy_info['ip']}:{proxy_info['port']}",
                    # Add credentials if required by proxy provider
                }
            )
            
            # Create context with location permissions
            context = await browser.new_context(
                locale="en-IN",
                geolocation={"latitude": latitude, "longitude": longitude},
                permissions=["geolocation"]
            )
            
            page = await context.new_page()
            
            # Set additional headers to mimic mobile device
            await page.set_extra_http_headers({
                "Accept-Language": "en-IN,en;q=0.9",
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
            })
            
            # Navigate to platform with search query
            search_urls = {
                "blinkit": f"https://blinkit.com/s/?q={query}",
                "zepto": f"https://www.zepto.com/search?query={query}",
                "bigbasket": f"https://www.bigbasket.com/pc/?q={query}",
                "instamart": f"https://www.swiggy.com/instamart/search?custom_back=true&query={query}"
            }
            
            if platform not in search_urls:
                await browser.close()
                return []
            
            try:
                await page.goto(search_urls[platform], wait_until="domcontentloaded", timeout=15000)
                
                # Wait for dynamic content to load
                await page.wait_for_timeout(5000)
                
                # Extract product data based on platform
                products = []
                
                if platform == "blinkit":
                    # Look for product elements in Blinkit
                    product_elements = await page.locator('div[data-testid*="product"], div[class*="Product"], article').all()
                    
                    for element in product_elements[:10]:  # Limit to 10 results
                        try:
                            # Extract product name
                            name_element = await element.query_selector('h3, [class*="name"], [data-testid*="title"], [class*="title"]')
                            name = await name_element.inner_text() if name_element else "Unknown Product"
                            
                            # Extract price
                            price_element = await element.query_selector('[class*="price"], [data-testid*="price"], [class*="amount"]')
                            price_text = await price_element.inner_text() if price_element else ""
                            
                            # Extract price number
                            if price_text:
                                # Remove currency symbols and extract number
                                price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace('₹', '').replace(',', '').strip())
                                if price_match:
                                    price = float(price_match.group())
                                    
                                    products.append({
                                        'platform': platform,
                                        'product_name': name.strip(),
                                        'price': price,
                                        'is_available': True,
                                        'scraped_at': datetime.now()
                                    })
                        except Exception as e:
                            continue  # Skip if parsing fails for this element
                
                elif platform == "zepto":
                    # Extract for Zepto
                    product_elements = await page.locator('[data-testid*="product"], [class*="product"]').all()
                    
                    for element in product_elements[:10]:
                        try:
                            name_element = await element.query_selector('h3, [class*="name"], [data-testid*="name"]')
                            name = await name_element.inner_text() if name_element else "Unknown Product"
                            
                            price_element = await element.query_selector('[class*="price"]')
                            price_text = await price_element.inner_text() if price_element else ""
                            
                            if price_text:
                                price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace('₹', '').replace(',', '').strip())
                                if price_match:
                                    price = float(price_match.group())
                                    
                                    products.append({
                                        'platform': platform,
                                        'product_name': name.strip(),
                                        'price': price,
                                        'is_available': True,
                                        'scraped_at': datetime.now()
                                    })
                        except Exception as e:
                            continue  # Skip if parsing fails
                
                elif platform == "bigbasket":
                    # Extract for BigBasket
                    product_elements = await page.locator('[data-testid*="product"], [class*="product"]').all()
                    
                    for element in product_elements[:10]:
                        try:
                            name_element = await element.query_selector('h3, [class*="name"], [data-testid*="name"]')
                            name = await name_element.inner_text() if name_element else "Unknown Product"
                            
                            price_element = await element.query_selector('[class*="price"], [class*="discnt-price"]')
                            price_text = await price_element.inner_text() if price_element else ""
                            
                            if price_text:
                                price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace('₹', '').replace(',', '').strip())
                                if price_match:
                                    price = float(price_match.group())
                                    
                                    products.append({
                                        'platform': platform,
                                        'product_name': name.strip(),
                                        'price': price,
                                        'is_available': True,
                                        'scraped_at': datetime.now()
                                    })
                        except Exception as e:
                            continue  # Skip if parsing fails
                
                elif platform == "instamart":
                    # Extract for Instamart
                    product_elements = await page.locator('[data-testid*="product"], [class*="product"]').all()
                    
                    for element in product_elements[:10]:
                        try:
                            name_element = await element.query_selector('h3, [class*="name"], [data-testid*="name"]')
                            name = await name_element.inner_text() if name_element else "Unknown Product"
                            
                            price_element = await element.query_selector('[class*="price"]')
                            price_text = await price_element.inner_text() if price_element else ""
                            
                            if price_text:
                                price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace('₹', '').replace(',', '').strip())
                                if price_match:
                                    price = float(price_match.group())
                                    
                                    products.append({
                                        'platform': platform,
                                        'product_name': name.strip(),
                                        'price': price,
                                        'is_available': True,
                                        'scraped_at': datetime.now()
                                    })
                        except Exception as e:
                            continue  # Skip if parsing fails
                
                await browser.close()
                return products
                
            except Exception as e:
                print(f"Error navigating to {platform}: {e}")
                await browser.close()
                return []
                
    except Exception as e:
        print(f"Error scraping {platform} with proxy: {e}")
        return []

@app.post("/api/search")
async def search_products_realtime(request: SearchRequest, background_tasks: BackgroundTasks):
    """
    Real-time search that triggers proxy-based scraping when user searches
    Data is temporarily stored and deleted after viewing
    """
    # Validate coordinates
    if not (-90 <= request.latitude <= 90) or not (-180 <= request.longitude <= 180):
        raise HTTPException(status_code=400, detail="Invalid coordinates")
    
    # Get nearest proxy based on user location
    proxy = get_nearest_proxy(request.latitude, request.longitude)
    if not proxy:
        # Use default proxy if none is close enough
        proxy = proxy_pool[0] if proxy_pool else None
        if not proxy:
            raise HTTPException(status_code=500, detail="No available proxies")
    
    # Create a new session ID
    session_id = str(uuid.uuid4())
    
    # Scrape all platforms concurrently using location-based proxies
    platforms = ["blinkit", "zepto", "bigbasket", "instamart"]
    tasks = [
        scrape_platform_real(platform, request.query, proxy, request.latitude, request.longitude)
        for platform in platforms
    ]
    
    results = await asyncio.gather(*tasks)
    
    # Flatten results
    all_results = []
    for platform_results in results:
        for result in platform_results:
            all_results.append(SearchResult(
                platform=result.get('platform'),
                product_name=result.get('product_name'),
                price=result.get('price'),
                is_available=result.get('is_available', True),
                scraped_at=result.get('scraped_at')
            ))
    
    # Create session with results
    session_data = {
        'session_id': session_id,
        'query': request.query,
        'results': all_results,
        'location': {
            'latitude': request.latitude,
            'longitude': request.longitude
        },
        'created_at': datetime.now(),
        'expires_at': datetime.now() + timedelta(minutes=30)  # Expire in 30 mins
    }
    
    # Store in temporary DB (would use PostgreSQL in production)
    search_sessions_db[session_id] = session_data
    
    # Schedule cleanup after 30 minutes
    background_tasks.add_task(schedule_cleanup, session_id)
    
    return SearchResponse(
        session_id=session_id,
        query=request.query,
        results=all_results,
        location={"latitude": request.latitude, "longitude": request.longitude},
        timestamp=datetime.now()
    )

async def schedule_cleanup(session_id: str):
    """Schedule cleanup of session data after 30 minutes"""
    await asyncio.sleep(1800)  # Sleep for 30 minutes
    if session_id in search_sessions_db:
        del search_sessions_db[session_id]
        print(f"Cleaned up session {session_id}")

@app.get("/api/session/{session_id}")
async def get_session_results(session_id: str):
    """Get results for a specific session"""
    if session_id not in search_sessions_db:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    
    session = search_sessions_db[session_id]
    
    # Check if session has expired
    if datetime.now() > session['expires_at']:
        del search_sessions_db[session_id]
        raise HTTPException(status_code=404, detail="Session expired")
    
    return {
        'session_id': session_id,
        'query': session['query'],
        'results': session['results'],
        'location': session['location'],
        'timestamp': session['created_at']
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "proxy_count": len(proxy_pool),
        "active_sessions": len(search_sessions_db),
        "timestamp": datetime.now().isoformat()
    }

# Initialize the proxy pool
initialize_proxy_pool()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)