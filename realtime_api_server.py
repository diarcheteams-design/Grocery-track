from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Optional
import asyncio

from realtime_scraper import RealTimeScraper

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# Initialize the real-time scraper
SCRAPINGANT_API_KEY = "749b046e3b0d4dc9a5569ce6f039f75b"
realtime_scraper = RealTimeScraper(SCRAPINGANT_API_KEY)

@app.get("/")
def read_root():
    return {"message": "Fresh Picks Pantry Real-Time API is running!"}

@app.get("/api/search")
def search_products(
    q: str = Query(..., min_length=1, description="Search query for products"),
    latitude: Optional[float] = Query(None, ge=-90, le=90, description="User's latitude"),
    longitude: Optional[float] = Query(None, ge=-180, le=180, description="User's longitude")
):
    """
    Search for products across all platforms in real-time
    """
    if not q or len(q.strip()) == 0:
        return {'results': []}
    
    # Perform real-time scraping
    products = realtime_scraper.search_all_platforms(q)
    
    # Format results for the frontend
    formatted_results = []
    for product in products:
        formatted_results.append({
            "id": f"{product['platform']}_{hash(product['name'])}",
            "name": product['name'],
            "price": product['price'],
            "originalPrice": product['original_price'],
            "unit": "",
            "image": product['image_url'] or 'https://via.placeholder.com/150x150',
            "platform": product['platform'],
            "available": product['available'],
            "discount": product['discount'],
            "query": product['query']
        })
    
    return {
        "searchQuery": q,
        "results": formatted_results
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)