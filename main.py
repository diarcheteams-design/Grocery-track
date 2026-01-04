from fastapi import FastAPI, HTTPException, Query, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import asyncio
import sys
import os
import io
import numpy as np
from PIL import Image
import kagglehub
import pandas as pd
import re
from datetime import datetime, timedelta
from geopy.distance import geodesic
import json

# Import OCR functionality from python-doctr
from doctr.models import ocr_predictor
from doctr.io import DocumentFile

# Add the backend directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

app = FastAPI(title="Fresh Picks Pantry - All-in-One Backend")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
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
    location: dict
    timestamp: datetime

# Global variables for caching
product_cache = {}
cache_timestamps = {}

def get_location_hash(latitude: float, longitude: float, precision: int = 2) -> str:
    """
    Create location hash for caching
    precision=2 means ~1.1km radius (0.01 degree ≈ 1.1km)
    """
    lat_rounded = round(latitude, precision)
    lon_rounded = round(longitude, precision)
    return f"{lat_rounded:.{precision}f}_{lon_rounded:.{precision}f}"

def get_city_from_coords(latitude: float, longitude: float) -> str:
    """Map coordinates to city/area name"""
    
    # Major city centers (expand this list)
    cities = {
        'Delhi': (28.7041, 77.1025),
        'Mumbai': (19.0760, 72.8777),
        'Bangalore': (12.9716, 77.5946),
        'Hyderabad': (17.3850, 78.4867),
        'Chennai': (13.0827, 80.2707),
        'Kolkata': (22.5726, 88.3639),
        'Pune': (18.5204, 73.8567),
        'Ahmedabad': (23.0225, 72.5714)
    }
    
    min_distance = float('inf')
    nearest_city = 'Unknown'
    
    for city, (city_lat, city_lon) in cities.items():
        dist = geodesic((latitude, longitude), (city_lat, city_lon)).km
        if dist < min_distance:
            min_distance = dist
            nearest_city = city
    
    return nearest_city if min_distance < 50 else 'Unknown'

def load_kaggle_datasets():
    """Load the Kaggle datasets at startup"""
    print("Loading data from Kaggle datasets...")
    
    # Load Blinkit data
    print("Loading Blinkit data...")
    blinkit_path = kagglehub.dataset_download("tomtillo/blinkit-grocery-list-price-city-date")
    blinkit_df = pd.read_csv(f"{blinkit_path}/blinkit_retail.csv")
    
    # Rename Blinkit columns to match expected format
    blinkit_df = blinkit_df.rename(columns={
        'Title': 'product_name',
        'Price_discount': 'price',
        'Price_original': 'mrp',
        'Tag': 'category'
    })
    
    # Clean price data - remove '₹' symbol and convert to float
    def clean_price(price_val):
        if isinstance(price_val, str):
            # Remove '₹' and any other non-numeric characters except decimal
            cleaned = re.sub(r'[^\d.]', '', price_val)
            try:
                return float(cleaned)
            except ValueError:
                return 0.0
        return float(price_val) if not pd.isna(price_val) else 0.0
    
    blinkit_df['price'] = blinkit_df['price'].apply(clean_price)
    blinkit_df['mrp'] = blinkit_df['mrp'].apply(lambda x: clean_price(x) if pd.notna(x) else 0.0)
    
    print(f"Loaded {len(blinkit_df)} Blinkit records")
    
    # Load Zepto data
    print("Loading Zepto data...")
    zepto_path = kagglehub.dataset_download("palvinder2006/zepto-inventory-dataset")
    zepto_df = pd.read_csv(f"{zepto_path}/zepto_v2.csv", encoding='latin-1')
    
    # Rename Zepto columns to match expected format
    zepto_df = zepto_df.rename(columns={
        'name': 'product_name',
        'discountedSellingPrice': 'price',
        'mrp': 'mrp',
        'Category': 'category'
    })
    
    # Clean price data for Zepto
    zepto_df['price'] = zepto_df['price'].apply(lambda x: x/100 if isinstance(x, (int, float)) else 0.0)
    zepto_df['mrp'] = zepto_df['mrp'].apply(lambda x: x/100 if pd.notna(x) and isinstance(x, (int, float)) else 0.0)
    
    print(f"Loaded {len(zepto_df)} Zepto records")
    
    return blinkit_df, zepto_df

# Load datasets at startup
try:
    BLINKIT_DF, ZEPTO_DF = load_kaggle_datasets()
except Exception as e:
    print(f"Error loading datasets: {e}")
    # Create empty DataFrames as fallback
    BLINKIT_DF = pd.DataFrame(columns=['product_name', 'price', 'mrp', 'category'])
    ZEPTO_DF = pd.DataFrame(columns=['product_name', 'price', 'mrp', 'category'])

def get_nearest_stores(latitude: float, longitude: float, platform: str, radius_km: float = 10.0) -> List[dict]:
    """Get nearest stores for a platform to the given location"""
    # This would normally query a database of store locations
    # For now, we'll return mock data
    stores = {
        'blinkit': [
            {'id': 'DL_001', 'lat': 28.7041, 'lon': 77.1025, 'area': 'Connaught Place', 'distance_km': 0.0},
            {'id': 'DL_002', 'lat': 28.6872, 'lon': 77.2296, 'area': 'Saket', 'distance_km': 12.5},
        ],
        'zepto': [
            {'id': 'DL_001', 'lat': 28.7041, 'lon': 77.1025, 'area': 'Central Delhi', 'distance_km': 0.0},
            {'id': 'DL_002', 'lat': 28.5355, 'lon': 77.3910, 'area': 'Noida', 'distance_km': 16.8},
        ]
    }
    
    if platform not in stores:
        return []
    
    # Calculate distances and filter by radius
    nearby_stores = []
    for store in stores[platform]:
        dist = geodesic((latitude, longitude), (store['lat'], store['lon'])).km
        if dist <= radius_km:
            store['distance_km'] = round(dist, 2)
            nearby_stores.append(store)
    
    return nearby_stores

@app.get("/")
def read_root():
    return {"message": "Fresh Picks Pantry API is running!"}

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "datasets_loaded": {
            "blinkit": len(BLINKIT_DF) if 'BLINKIT_DF' in globals() else 0,
            "zepto": len(ZEPTO_DF) if 'ZEPTO_DF' in globals() else 0
        },
        "timestamp": datetime.now().isoformat()
    }

# OCR Endpoints using python-doctr
@app.post("/api/ocr/extract-text")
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

        # Extract detailed information
        pages = result.pages
        words = []

        for page in pages:
            for block in page.blocks:
                for line in block.lines:
                    for word in line.words:
                        words.append({
                            'text': word.value,
                            'confidence': float(word.confidence),
                            'geometry': word.geometry
                        })

        return {
            'extracted_text': extracted_text,
            'words': words,
            'word_count': len(words),
            'status': 'success'
        }

    except Exception as e:
        return {
            'error': str(e),
            'status': 'error'
        }

@app.post("/api/ocr/extract-products")
async def extract_products_from_image(file: UploadFile = File(...)):
    """
    Extract product names and prices from an uploaded receipt/image using OCR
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

        # Extract product-price pairs using regex patterns
        import re

        # Split text into lines
        lines = extracted_text.split('\n')
        products = []

        for line in lines:
            line = line.strip()
            if len(line) < 3:  # Skip very short lines
                continue

            # Look for price indicators in the line
            # Common price patterns
            price_patterns = [r'₹\s*([\d,]+(?:\.\d{2})?)', r'Rs\.?\s*([\d,]+(?:\.\d{2})?)']

            for pattern in price_patterns:
                matches = re.findall(pattern, line, re.IGNORECASE)
                for match in matches:
                    # Clean price string
                    clean_price = match.replace(',', '')
                    try:
                        price = float(clean_price)

                        # Extract potential product name (text before the price)
                        price_pos = re.search(pattern, line, re.IGNORECASE).start()
                        product_part = line[:price_pos].strip()

                        # Clean product name (remove common prefixes/suffixes)
                        product_part = re.sub(r'(?:qty|quantity|pcs?|kg|g|ml|l)\s*[:\-]?\s*\d*\.?\d*', '', product_part, flags=re.IGNORECASE)
                        product_part = product_part.strip(' -:;,')

                        if len(product_part) > 2:  # Meaningful product name
                            products.append({
                                'product_name': product_part,
                                'price': price,
                                'raw_line': line
                            })
                    except ValueError:
                        continue  # Skip if price conversion fails

        return {
            'products': products,
            'extracted_text': extracted_text,
            'total_products': len(products),
            'status': 'success'
        }

    except Exception as e:
        return {
            'error': str(e),
            'status': 'error'
        }

@app.get("/api/search")
async def search_products(
    q: str = Query(..., description="Search query"),
    latitude: float = Query(..., description="Latitude"),
    longitude: float = Query(..., description="Longitude"),
    city: Optional[str] = Query(None, description="City name")
):
    """Search for products across all platforms with location-based pricing"""
    
    # Validate inputs
    if not q or len(q.strip()) == 0:
        raise HTTPException(status_code=400, detail="Query parameter is required")

    if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
        raise HTTPException(status_code=400, detail="Invalid coordinates")
    
    query = q.strip().lower()
    
    # Generate location hash for caching
    location_hash = get_location_hash(latitude, longitude)
    cache_key = f"search:{query}:{location_hash}"
    
    # Check cache first
    if cache_key in product_cache:
        # Check if cache is still valid (less than 15 minutes old)
        cache_time = cache_timestamps.get(cache_key, datetime.min)
        if datetime.now() - cache_time < timedelta(minutes=15):
            print("Returning cached results")
            cached_result = product_cache[cache_key]
            return {
                **cached_result,
                'cached': True,
                'location': {
                    'city': get_city_from_coords(latitude, longitude),
                    'coordinates': f"{latitude:.4f},{longitude:.4f}",
                    'nearby_stores': {
                        'blinkit': get_nearest_stores(latitude, longitude, 'blinkit'),
                        'zepto': get_nearest_stores(latitude, longitude, 'zepto')
                    }
                }
            }
    
    # Perform search on loaded datasets
    blinkit_results = BLINKIT_DF[
        BLINKIT_DF['product_name'].str.lower().str.contains(query, na=False)
    ]
    
    zepto_results = ZEPTO_DF[
        ZEPTO_DF['product_name'].str.lower().str.contains(query, na=False)
    ]
    
    # Process Blinkit results
    blinkit_products = []
    for _, row in blinkit_results.iterrows():
        if pd.notna(row['product_name']) and pd.notna(row['price']):
            blinkit_products.append({
                'id': f"blinkit_{row.name}",
                'platform': 'blinkit',
                'product_name': str(row['product_name']),
                'price': float(row['price']),
                'mrp': float(row['mrp']) if pd.notna(row['mrp']) else float(row['price']),
                'category': str(row['category']) if pd.notna(row['category']) else 'General',
                'is_available': True
            })
    
    # Process Zepto results
    zepto_products = []
    for _, row in zepto_results.iterrows():
        if pd.notna(row['product_name']) and pd.notna(row['price']):
            zepto_products.append({
                'id': f"zepto_{row.name}",
                'platform': 'zepto',
                'product_name': str(row['product_name']),
                'price': float(row['price']),
                'mrp': float(row['mrp']) if pd.notna(row['mrp']) else float(row['price']),
                'category': str(row['category']) if pd.notna(row['category']) else 'General',
                'is_available': True
            })
    
    # Combine all results
    all_results = blinkit_products + zepto_products
    
    # Sort by price
    all_results.sort(key=lambda x: x['price'])
    
    # Create response
    response = {
        'session_id': f"session_{int(datetime.now().timestamp())}",
        'query': q,
        'results': all_results,
        'total_results': len(all_results),
        'platform_results': {
            'blinkit': len(blinkit_products),
            'zepto': len(zepto_products)
        },
        'cached': False,
        'location': {
            'city': get_city_from_coords(latitude, longitude),
            'coordinates': f"{latitude:.4f},{longitude:.4f}",
            'nearby_stores': {
                'blinkit': get_nearest_stores(latitude, longitude, 'blinkit'),
                'zepto': get_nearest_stores(latitude, longitude, 'zepto')
            }
        },
        'timestamp': datetime.now().isoformat()
    }
    
    # Cache the results
    product_cache[cache_key] = response
    cache_timestamps[cache_key] = datetime.now()
    
    return response

# OCR functionality using python-doctr
@app.post("/api/ocr/extract")
async def extract_text_from_image(file: UploadFile = File(...)):
    """Extract text from an uploaded image using python-doctr"""
    try:
        # Read image file
        contents = await file.read()
        
        # Convert to PIL Image
        image = Image.open(io.BytesIO(contents))
        
        # Convert to numpy array (Doctr format)
        img_array = np.array(image)
        
        # Initialize OCR model (using python-doctr)
        from doctr.models import ocr_predictor
        from doctr.io import DocumentFile
        
        model = ocr_predictor(pretrained=True)
        
        # Perform OCR
        if len(img_array.shape) == 3:  # Color image
            result = model([img_array])
        else:  # Grayscale
            result = model([img_array])
        
        # Extract text
        extracted_text = result.render()
        
        # Extract detailed information
        pages = result.pages
        words = []
        
        for page in pages:
            for block in page.blocks:
                for line in block.lines:
                    for word in line.words:
                        words.append({
                            'text': word.value,
                            'confidence': float(word.confidence),
                            'geometry': word.geometry
                        })
        
        return {
            'extracted_text': extracted_text,
            'words': words,
            'word_count': len(words),
            'status': 'success'
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'status': 'error'
        }

@app.post("/api/ocr/extract-products")
async def extract_products_from_image(file: UploadFile = File(...)):
    """Extract product names and prices from an uploaded receipt/image using OCR"""
    try:
        # Read image file
        contents = await file.read()
        
        # Convert to PIL Image
        image = Image.open(io.BytesIO(contents))
        
        # Convert to numpy array (Doctr format)
        img_array = np.array(image)
        
        # Initialize OCR model (using python-doctr)
        from doctr.models import ocr_predictor
        
        model = ocr_predictor(pretrained=True)
        
        # Perform OCR
        if len(img_array.shape) == 3:  # Color image
            result = model([img_array])
        else:  # Grayscale
            result = model([img_array])
        
        # Extract text
        extracted_text = result.render()
        
        # Simple product/price extraction from the text
        import re
        
        # Look for potential product-price combinations
        lines = extracted_text.split('\n')
        products = []
        
        for line in lines:
            # Look for patterns like "Product Name [price]" or "Product Name Rs. [number]"
            # This is a basic heuristic - in production, use more sophisticated NLP
            price_matches = re.findall(r'([\d,]+(?:\.\d{2})?)', line)
            if price_matches:
                # Try to extract product name (text before the price)
                for price_match in price_matches:
                    # Remove the price from the line to get product name
                    clean_line = re.sub(r'Rs\.?\s*' + price_match, '', line, flags=re.IGNORECASE)
                    clean_line = re.sub(r'₹\s*' + price_match, '', clean_line, flags=re.IGNORECASE)
                    clean_line = re.sub(r'\d+\.?\d*', '', clean_line)  # Remove any remaining numbers
                    product_name = clean_line.strip()
                    
                    if len(product_name) > 2:  # Meaningful product name
                        products.append({
                            'product_name': product_name,
                            'price': float(price_match.replace(',', '')),
                            'raw_line': line.strip()
                        })
        
        return {
            'products': products,
            'extracted_text': extracted_text,
            'total_products': len(products),
            'status': 'success'
        }
        
    except Exception as e:
        return {
            'error': str(e),
            'status': 'error'
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)