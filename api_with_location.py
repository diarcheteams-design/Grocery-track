from fastapi import FastAPI, HTTPException, Query, File, UploadFile, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import asyncio
import sys
import os
import io
import numpy as np
from PIL import Image

# Add the backend directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import all required modules
from utils.location import get_location_hash, get_city_from_coords
from utils.cache import cache_manager
from utils.aggregator import aggregate_results
from scrapers.blinkit_scraper import BlinkitScraper
from scrapers.zepto_scraper import ZeptoScraper
from scrapers.bigbasket_scraper import BigBasketScraper
from scrapers.instamart_scraper import InstamartScraper
from utils.proxy_manager import proxy_pool
from utils.store_mapper import store_mapper

# Import OCR functionality
from doctr.models import ocr_predictor
from doctr.io import DocumentFile

app = FastAPI(title="Fresh Picks Pantry - Price Comparison API with Location Services")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class SearchRequest(BaseModel):
    query: str
    latitude: float
    longitude: float
    city: Optional[str] = None

@app.get("/")
def read_root():
    return {"message": "Fresh Picks Pantry API is running!"}

@app.get("/api/user-location")
async def get_user_location_endpoint(request: Request):
    """
    Get user's approximate location based on IP address
    """
    try:
        # Get user's IP address
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            ip = forwarded_for.split(",")[0]
        else:
            ip = request.client.host
        
        # For demo purposes, return a default location
        # In a real implementation, you would use a geolocation service
        # to determine the user's location based on their IP
        
        # For now, return a default location in Delhi
        return {
            "latitude": 28.7041,
            "longitude": 77.1025,
            "city": "Delhi",
            "country": "India",
            "ip_address": ip,
            "accuracy": "city"
        }
    except Exception as e:
        # If location detection fails, return a default location
        return {
            "latitude": 28.7041,
            "longitude": 77.1025,
            "city": "Delhi",
            "country": "India",
            "ip_address": "unknown",
            "accuracy": "default",
            "message": f"Location detection failed: {str(e)}, using default location"
        }

@app.get("/api/search")
async def search_products(
    q: str = Query(..., description="Search query"),
    latitude: Optional[float] = Query(None, description="Latitude"),
    longitude: Optional[float] = Query(None, description="Longitude"),
    location: Optional[str] = Query(None, description="Location string (e.g., Delhi, Mumbai)")
):
    """
    Search for products across all platforms with location-based pricing
    Accepts either coordinates (latitude, longitude) or a location string
    """
    # Validate inputs
    if not q or len(q.strip()) == 0:
        raise HTTPException(status_code=400, detail="Query parameter is required")

    # Handle location - either coordinates or use defaults
    if latitude is not None and longitude is not None:
        # Validate coordinates are within valid ranges
        if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
            raise HTTPException(status_code=400, detail="Invalid coordinates")
    else:
        # Default to Delhi if no coordinates provided
        latitude, longitude = 28.7041, 77.1025
    
    # Generate location hash for caching
    location_hash = get_location_hash(latitude, longitude)
    cache_key = f"search:{q.lower()}:{location_hash}"
    
    # Check cache first
    cached_result = cache_manager.get(cache_key)
    if cached_result:
        return {
            **cached_result,
            'cached': True,
            'location': {
                'city': get_city_from_coords(latitude, longitude),
                'coordinates': f"{latitude:.4f},{longitude:.4f}"
            }
        }

    # Initialize scrapers
    scrapers = [
        BlinkitScraper(proxy_pool, store_mapper),
        ZeptoScraper(proxy_pool, store_mapper),
        BigBasketScraper(proxy_pool, store_mapper),
        InstamartScraper(proxy_pool, store_mapper)
    ]

    # Scrape all platforms in parallel
    tasks = [
        scraper.scrape(q, latitude, longitude)
        for scraper in scrapers
    ]

    try:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        platform_data = {}
        for scraper, result in zip(scrapers, results):
            if isinstance(result, Exception):
                print(f"Error scraping {scraper.platform}: {result}")
                platform_data[scraper.platform] = []
            else:
                platform_data[scraper.platform] = result

        # Aggregate results
        aggregated = aggregate_results(platform_data)

        # Add location metadata
        response = {
            **aggregated,
            'cached': False,
            'location': {
                'city': get_city_from_coords(latitude, longitude),
                'coordinates': f"{latitude:.4f},{longitude:.4f}",
                'nearby_stores': store_mapper.get_all_nearby_stores(latitude, longitude)
            }
        }

        # Cache for 15 minutes
        cache_manager.set(cache_key, response, ttl=900)

        return response

    except Exception as e:
        print(f"Search error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": __import__('datetime').datetime.now().isoformat(),
        "services": {
            "proxy_pool": "active",
            "store_mapper": "active", 
            "cache": "active"
        }
    }

# OCR Endpoints
import io

@app.post("/api/ocr/extract")
async def extract_text_from_image(file: UploadFile = File(...)):
    """
    Extract text from an uploaded image using python-doctr
    """
    try:
        # Read image file
        contents = await file.read()

        # Convert to PIL Image
        image = Image.open(io.BytesIO(contents))

        # Convert to numpy array (Doctr format)
        img_array = np.array(image)

        # Initialize OCR model
        model = ocr_predictor(pretrained=True)

        # Perform OCR
        if len(img_array.shape) == 3:  # Color image
            result = model([img_array])
        else:  # Grayscale
            result = model([img_array])

        # Extract text
        extracted_text = result.render()

        # Also return detailed information
        pages = result.pages
        all_words = []

        for page in pages:
            for block in page.blocks:
                for line in block.lines:
                    for word in line.words:
                        all_words.append({
                            'text': word.value,
                            'confidence': float(word.confidence),
                            'bbox': word.geometry
                        })

        return {
            "extracted_text": extracted_text,
            "words": all_words,
            "word_count": len(all_words),
            "status": "success"
        }

    except Exception as e:
        return {
            "error": str(e),
            "status": "error"
        }

@app.post("/api/ocr/extract-products")
async def extract_products_from_image(file: UploadFile = File(...)):
    """
    Extract product names and prices from a receipt/image using OCR
    """
    try:
        # Read image file
        contents = await file.read()
        
        # Convert to PIL Image
        image = Image.open(io.BytesIO(contents))
        
        # Convert to numpy array (Doctr format)
        img_array = np.array(image)
        
        # Initialize OCR model
        model = ocr_predictor(pretrained=True)
        
        # Perform OCR
        if len(img_array.shape) == 3:  # Color image
            result = model([img_array])
        else:  # Grayscale
            result = model([img_array])
        
        # Extract text
        extracted_text = result.render()
        
        # Simple product/price extraction (could be enhanced with ML)
        import re
        
        # Extract potential product-price pairs
        lines = extracted_text.split('\n')
        products = []
        
        for line in lines:
            # Look for lines that might contain products and prices
            # This is a basic heuristic - in practice, you'd use more sophisticated NLP
            price_match = re.search(r'(\d+\.?\d*)', line)
            if price_match and len(line) > 5:  # At least 5 chars to avoid single digits
                # Try to extract product name (everything before price)
                price_pos = line.find(price_match.group())
                product_part = line[:price_pos].strip()
                
                if len(product_part) > 2:  # Meaningful product name
                    products.append({
                        'product': product_part,
                        'price': float(price_match.group()),
                        'raw_line': line.strip()
                    })
        
        return {
            "products": products,
            "extracted_text": extracted_text,
            "total_products": len(products),
            "status": "success"
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "status": "error"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)