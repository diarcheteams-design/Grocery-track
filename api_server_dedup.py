from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import kagglehub
import pandas as pd
import uvicorn
import sys
import io
from PIL import Image
import numpy as np

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*']
)

print('Loading data from Kaggle datasets...')
try:
    # Load the dataset once at startup
    print('Loading Blinkit data...')
    blinkit_path = kagglehub.dataset_download('tomtillo/blinkit-grocery-list-price-city-date')
    blinkit_df = pd.read_csv(f'{blinkit_path}/blinkit_retail.csv')

    # Rename Blinkit columns to match expected format
    blinkit_df = blinkit_df.rename(columns={
        'Title': 'product_name',
        'Price_discount': 'price',
        'Price_original': 'mrp',
        'Tag': 'category'
    })

    print('Loading Zepto data...')
    zepto_path = kagglehub.dataset_download('palvinder2006/zepto-inventory-dataset')
    zepto_df = pd.read_csv(f'{zepto_path}/zepto_v2.csv', encoding='latin-1')

    # Rename Zepto columns to match expected format
    zepto_df = zepto_df.rename(columns={
        'name': 'product_name',
        'discountedSellingPrice': 'price',
        'mrp': 'mrp',
        'Category': 'category'
    })

    print('Data loaded successfully!')
except Exception as e:
    print(f'Error loading data: {e}')
    sys.exit(1)

@app.get('/')
def read_root():
    return {'message': 'Fresh Picks Pantry API is running!'}

@app.get('/api/search')
def search_products(q: str = ''):
    try:
        if not q or len(q.strip()) == 0:
            return {'results': []}

        query = q.strip().lower()

        # Dictionary to store products by name to avoid duplicates
        product_dict = {}

        # Process Blinkit data
        for idx, row in blinkit_df.iterrows():
            if pd.notna(row['product_name']) and pd.notna(row['price']):
                product_name = str(row['product_name']).lower()
                if query in product_name:
                    # Format price - handle both string (with ₹) and numeric formats
                    price_str = str(row['price'])
                    if '₹' in price_str:
                        price = float(price_str.replace('₹', '').replace(' ', ''))
                    else:
                        price = float(row['price'])

                    mrp_str = str(row['mrp'])
                    if pd.notna(row['mrp']) and '₹' in mrp_str:
                        mrp = float(mrp_str.replace('₹', '').replace(' ', ''))
                    elif pd.notna(row['mrp']):
                        mrp = float(row['mrp'])
                    else:
                        mrp = price

                    # Check if product already exists
                    product_key = product_name
                    if product_key in product_dict:
                        # Add platform to existing product if not already there
                        existing_platforms = [p['platform'] for p in product_dict[product_key]['allPrices']]
                        if 'blinkit' not in existing_platforms:
                            product_dict[product_key]['allPrices'].append({
                                'platform': 'blinkit',
                                'platform_name': 'Blinkit',
                                'price': price,
                                'mrp': mrp,
                                'available': True,
                                'url': '#'
                            })
                    else:
                        # Create new product
                        product_dict[product_key] = {
                            'id': f'blinkit_{idx}',
                            'name': str(row['product_name']),
                            'description': str(row.get('category', '')) if pd.notna(row.get('category')) else '',
                            'price': price,
                            'priceUnit': '',
                            'image': 'https://via.placeholder.com/100x100',
                            'category': str(row.get('category', '')) if pd.notna(row.get('category')) else 'General',
                            'bestPrice': price,
                            'allPrices': [{
                                'platform': 'blinkit',
                                'platform_name': 'Blinkit',
                                'price': price,
                                'mrp': mrp,
                                'available': True,
                                'url': '#'
                            }]
                        }

        # Process Zepto data
        for idx, row in zepto_df.iterrows():
            if pd.notna(row['product_name']) and pd.notna(row['price']):
                product_name = str(row['product_name']).lower()
                if query in product_name:
                    # Format price - Zepto prices are typically in cents, so divide by 100
                    zepto_price = float(row['price']) / 100 if isinstance(row['price'], (int, float)) else float(row['price'])
                    zepto_mrp = float(row['mrp']) / 100 if pd.notna(row['mrp']) and row['mrp'] > 0 else zepto_price

                    # Check if product already exists
                    product_key = product_name
                    if product_key in product_dict:
                        # Add platform to existing product if not already there
                        existing_platforms = [p['platform'] for p in product_dict[product_key]['allPrices']]
                        if 'zepto' not in existing_platforms:
                            product_dict[product_key]['allPrices'].append({
                                'platform': 'zepto',
                                'platform_name': 'Zepto',
                                'price': zepto_price,
                                'mrp': zepto_mrp,
                                'available': True,
                                'url': '#'
                            })
                    else:
                        # Create new product
                        product_dict[product_key] = {
                            'id': f'zepto_{idx}',
                            'name': str(row['product_name']),
                            'description': str(row.get('category', '')) if pd.notna(row.get('category')) else '',
                            'price': zepto_price,
                            'priceUnit': str(row.get('weightInGms', '')) + 'g' if pd.notna(row.get('weightInGms')) and row.get('weightInGms') != 0 else 'unit',
                            'image': 'https://via.placeholder.com/100x100',
                            'category': str(row.get('category', '')) if pd.notna(row.get('category')) else 'General',
                            'bestPrice': zepto_price,
                            'allPrices': [{
                                'platform': 'zepto',
                                'platform_name': 'Zepto',
                                'price': zepto_price,
                                'mrp': zepto_mrp,
                                'available': True,
                                'url': '#'
                            }]
                        }

        # Convert dictionary to list
        results = list(product_dict.values())

        # Calculate best price for each product
        for product in results:
            available_prices = [p['price'] for p in product['allPrices'] if p['available']]
            if available_prices:
                best_price = min(available_prices)
                product['bestPrice'] = best_price
            else:
                product['bestPrice'] = None

        # Sort by best price
        results.sort(key=lambda x: x['bestPrice'] or float('inf'))

        return {'results': results}
    except Exception as e:
        print(f'Error in search: {str(e)}')
        import traceback
        traceback.print_exc()
        return {'results': []}

# OCR endpoints
class OCRResponse(BaseModel):
    extracted_text: str
    products: List[dict]
    prices: List[float]

@app.post("/api/ocr/extract")
async def extract_from_image(file: UploadFile = File(...)):
    """Extract text and products from an uploaded image"""
    try:
        # Read image file
        image_bytes = await file.read()
        
        # Create PIL Image from bytes
        image = Image.open(io.BytesIO(image_bytes))
        
        # Convert to numpy array for Doctr
        img_array = np.array(image)
        
        # Initialize Doctr model
        from doctr.models import ocr_predictor
        from doctr.io import DocumentFile
        
        model = ocr_predictor(pretrained=True)
        
        # Process single image
        if len(img_array.shape) == 3:  # RGB image
            doc = [img_array]
        else:
            doc = [img_array]
        
        # Perform OCR
        result = model(doc)
        extracted_text = result.render()
        
        # Basic product/price extraction from text
        import re
        products = []
        prices = []
        
        # Extract potential prices
        price_patterns = [
            r'[₹$€£]\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',  # Currency symbol followed by amount
            r'(\d+(?:,\d{3})*(?:\.\d{2})?)\s*[₹$€£]',  # Amount followed by currency symbol
            r'\b(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\b',  # Standalone decimal numbers (reasonable prices)
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, extracted_text, re.IGNORECASE)
            for match in matches:
                try:
                    # Remove commas for proper float conversion
                    clean_match = match.replace(',', '')
                    price = float(clean_match)
                    if 0.1 < price < 100000:  # Reasonable price range
                        prices.append(price)
                except ValueError:
                    continue
        
        # Extract product names (simple heuristic - words near prices)
        lines = extracted_text.split('\n')
        for line in lines:
            for price in prices:
                if str(price) in line:
                    # Extract potential product name from the line
                    # Remove price and currency symbols
                    clean_line = re.sub(r'[₹$€£]\s*\d+\.?\d*', '', line, flags=re.IGNORECASE)
                    clean_line = re.sub(r'\d+\.?\d*\s*[₹$€£]', '', clean_line, flags=re.IGNORECASE)
                    clean_line = re.sub(r'\d+\.?\d*', '', clean_line)  # Remove standalone numbers too
                    product_name = clean_line.strip()
                    if len(product_name) > 2:  # Valid product name
                        products.append({
                            'name': product_name,
                            'estimated_price': price,
                            'extracted_from': line.strip()
                        })
        
        return {
            'extracted_text': extracted_text,
            'products': products,
            'prices': prices
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing error: {str(e)}")

@app.post("/api/ocr/extract-text")
async def extract_text_only(file: UploadFile = File(...)):
    """Extract only text from an uploaded image"""
    try:
        # Read image file
        image_bytes = await file.read()
        
        # Create PIL Image from bytes
        image = Image.open(io.BytesIO(image_bytes))
        
        # Convert to numpy array for Doctr
        img_array = np.array(image)
        
        # Initialize Doctr model
        from doctr.models import ocr_predictor
        from doctr.io import DocumentFile
        
        model = ocr_predictor(pretrained=True)
        
        # Process single image
        if len(img_array.shape) == 3:  # RGB image
            doc = [img_array]
        else:
            doc = [img_array]
        
        # Perform OCR
        result = model(doc)
        extracted_text = result.render()
        
        return {"extracted_text": extracted_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing error: {str(e)}")

@app.post("/api/ocr/extract-products")
async def extract_products_only(file: UploadFile = File(...)):
    """Extract only products from an uploaded image"""
    try:
        # Read image file
        image_bytes = await file.read()
        
        # Create PIL Image from bytes
        image = Image.open(io.BytesIO(image_bytes))
        
        # Convert to numpy array for Doctr
        img_array = np.array(image)
        
        # Initialize Doctr model
        from doctr.models import ocr_predictor
        from doctr.io import DocumentFile
        
        model = ocr_predictor(pretrained=True)
        
        # Process single image
        if len(img_array.shape) == 3:  # RGB image
            doc = [img_array]
        else:
            doc = [img_array]
        
        # Perform OCR
        result = model(doc)
        extracted_text = result.render()
        
        # Basic product extraction from text
        import re
        products = []
        
        # Extract product names (simple heuristic - look for common patterns)
        lines = extracted_text.split('\n')
        for line in lines:
            # Look for potential products with prices
            price_match = re.search(r'(\d+\.?\d*)', line)
            if price_match:
                price = float(price_match.group(1))
                if 0.1 < price < 100000:  # Reasonable price range
                    # Extract potential product name from the line
                    clean_line = re.sub(r'[₹$€£]\s*\d+\.?\d*', '', line, flags=re.IGNORECASE)
                    clean_line = re.sub(r'\d+\.?\d*\s*[₹$€£]', '', clean_line, flags=re.IGNORECASE)
                    clean_line = re.sub(r'\d+\.?\d*', '', clean_line)  # Remove standalone numbers too
                    product_name = clean_line.strip()
                    if len(product_name) > 2:  # Valid product name
                        products.append({
                            'name': product_name,
                            'estimated_price': price,
                            'extracted_from': line.strip()
                        })
        
        return {"products": products}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing error: {str(e)}")

if __name__ == '__main__':
    print('Starting server on port 8000...')
    uvicorn.run(app, host='0.0.0.0', port=8000, log_level='info')