from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware # Import SessionMiddleware
import os
import asyncio
from typing import List, Dict, Optional

from scrapers.blinkit_scraper import BlinkitScraper
from scrapers.zepto_scraper import ZeptoScraper
from scrapers.bigbasket_scraper import BigBasketScraper
from scrapers.instamart_scraper import InstamartScraper

from utils.proxy_manager import ProxyPool, PROXY_LIST
from utils.store_mapper import DarkStoreMapper
from utils.data_processor import data_processor # Import data_processor
import redis # Import redis

app = FastAPI()

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Load secret key for session middleware
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("SECRET_KEY environment variable not set. Session middleware cannot be configured.")

# Load Redis URL
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
try:
    redis_client = redis.from_url(REDIS_URL)
    redis_client.ping()
    print("Connected to Redis successfully!")
except redis.exceptions.ConnectionError as e:
    print(f"Could not connect to Redis: {e}. Caching will be disabled.")
    redis_client = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True # Allow cookies for session management
)

app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY) # Add SessionMiddleware

# Initialize components
SCRAPINGANT_API_KEY = os.getenv("SCRAPINGANT_API_KEY")
if not SCRAPINGANT_API_KEY:
    print("WARNING: SCRAPINGANT_API_KEY not set. Scraping will be done directly without ScrapingAnt.")

proxy_pool = ProxyPool(PROXY_LIST)
store_mapper = DarkStoreMapper()

# Initialize scrapers
blinkit_scraper = BlinkitScraper(proxy_pool, store_mapper, SCRAPINGANT_API_KEY)
zepto_scraper = ZeptoScraper(proxy_pool, store_mapper, SCRAPINGANT_API_KEY)
bigbasket_scraper = BigBasketScraper(proxy_pool, store_mapper, SCRAPINGANT_API_KEY)
instamart_scraper = InstamartScraper(proxy_pool, store_mapper, SCRAPINGANT_API_KEY)

@app.post("/api/location")
async def set_location(request: Request, latitude: float, longitude: float):
    request.session["latitude"] = latitude
    request.session["longitude"] = longitude
    print(f"Location set in session: lat={latitude}, lon={longitude}")
    return {"message": "Location set successfully"}

@app.get("/api/location")
async def get_location(request: Request):
    latitude = request.session.get("latitude")
    longitude = request.session.get("longitude")
    if latitude is not None and longitude is not None:
        return {"latitude": latitude, "longitude": longitude}
    raise HTTPException(status_code=404, detail="Location not found in session")

@app.get("/api/search")
async def search_products(
    q: str = Query(..., min_length=1, description="Search query for products"),
    latitude: Optional[float] = Query(None, ge=-90, le=90, description="User's latitude"),
    longitude: Optional[float] = Query(None, ge=-180, le=180, description="User's longitude")
):
    # If latitude/longitude are not provided in query, try to get from session
    if latitude is None and longitude is None:
        session_latitude = request.session.get("latitude")
        session_longitude = request.session.get("longitude")
        if session_latitude is not None and session_longitude is not None:
            latitude = session_latitude
            longitude = session_longitude
        else:
            raise HTTPException(status_code=400, detail="Location not provided and not found in session. Please provide latitude and longitude.")

    print(f"Received search request for '{q}' at lat: {latitude}, lon: {longitude}")
    
    # Call all scrapers in parallel
    results_from_scrapers = await asyncio.gather(
        blinkit_scraper.scrape(q, latitude, longitude),
        zepto_scraper.scrape(q, latitude, longitude),
        bigbasket_scraper.scrape(q, latitude, longitude),
        instamart_scraper.scrape(q, latitude, longitude)
    )

    all_products = []
    for platform_products in results_from_scrapers:
        all_products.extend(platform_products)
    
    # Implement caching logic
    cache_key = _generate_location_hash(latitude, longitude) + ":" + q.lower()
    cached_data = _get_from_cache(cache_key)

    if cached_data:
        print(f"Cache hit for query '{q}' at lat: {latitude}, lon: {longitude}")
        return cached_data

    print(f"Cache miss for query '{q}' at lat: {latitude}, lon: {longitude}. Scraping and processing...")

    # Perform product matching and aggregation
    matched_groups = data_processor.match_products_across_platforms(all_products)

    final_results = []
    for group in matched_groups:
        lowest_price_info = data_processor.calculate_best_price(group['products'])
        
        # Format matched products for the final output
        formatted_matched_products = []
        for product in group['products']:
            formatted_matched_products.append({
                "platform": product['platform'],
                "image": product.get('image', 'https://via.placeholder.com/150x150'),
                "name": product['name'],
                "price": product['price'],
                "originalPrice": product.get('originalPrice', product['price']),
                "unit": product.get('unit', ''),
                "discount": product.get('discount', '0%')
            })

        final_results.append({
            "matchedProducts": formatted_matched_products,
            "lowestPrice": {
                "platform": lowest_price_info['platform'],
                "price": lowest_price_info['price']
            } if lowest_price_info else None,
            "canonicalName": group['name'], # Add canonical name for display
            "canonicalBrand": group['brand'] # Add canonical brand for display
        })
    
    response_data = {
        "searchQuery": q,
        "location": {"lat": latitude, "lng": longitude},
        "timestamp": int(time.time() * 1000), # Add timestamp
        "results": final_results
    }

    _save_to_cache(cache_key, response_data)
    
    return response_data

# Helper functions for caching
def _generate_location_hash(lat: float, lng: float) -> str:
    """Generate a location hash by rounding lat/lng to 2 decimal places."""
    rounded_lat = round(lat * 100) / 100
    rounded_lng = round(lng * 100) / 100
    return f"{rounded_lat}_{rounded_lng}"

def _save_to_cache(key: str, data: Dict, ttl: int = 300): # TTL in seconds (5 minutes)
    """Save data to Redis cache with a TTL."""
    if redis_client:
        try:
            redis_client.setex(key, ttl, json.dumps(data))
            print(f"Saved to cache: {key}")
        except Exception as e:
            print(f"Error saving to Redis cache: {e}")

def _get_from_cache(key: str) -> Optional[Dict]:
    """Retrieve data from Redis cache."""
    if redis_client:
        try:
            cached_data = redis_client.get(key)
            if cached_data:
                print(f"Retrieved from cache: {key}")
                return json.loads(cached_data)
        except Exception as e:
            print(f"Error retrieving from Redis cache: {e}")
    return None

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)