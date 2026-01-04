from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
import asyncio
import uuid
from datetime import datetime, timedelta
import re
import sys
import os

# Add the backend directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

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
        # This would be implemented with playwright in a real scenario
        # For now, returning simulated data to demonstrate the concept
        import random
        
        # Simulate different results based on platform
        simulated_products = []
        
        if platform == "blinkit":
            simulated_products = [
                {"product_name": f"{query} - Blinkit Premium", "price": round(random.uniform(50, 200), 2)},
                {"product_name": f"{query} - Blinkit Regular", "price": round(random.uniform(40, 180), 2)},
            ]
        elif platform == "zepto":
            simulated_products = [
                {"product_name": f"{query} - Zepto Organic", "price": round(random.uniform(55, 220), 2)},
                {"product_name": f"{query} - Zepto Standard", "price": round(random.uniform(45, 190), 2)},
            ]
        elif platform == "bigbasket":
            simulated_products = [
                {"product_name": f"{query} - BigBasket Farm Fresh", "price": round(random.uniform(48, 195), 2)},
            ]
        elif platform == "instamart":
            simulated_products = [
                {"product_name": f"{query} - Instamart Quick", "price": round(random.uniform(52, 210), 2)},
            ]
        
        results = []
        for product in simulated_products:
            results.append({
                'platform': platform,
                'product_name': product['product_name'],
                'price': product['price'],
                'is_available': True,
                'scraped_at': datetime.now()
            })
        
        # Simulate network delay
        await asyncio.sleep(1)
        return results
    except Exception as e:
        print(f"Error scraping {platform}: {e}")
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