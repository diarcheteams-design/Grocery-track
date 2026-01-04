from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import kagglehub
import pandas as pd
import uvicorn
import sys
import re
from typing import List, Dict, Optional
import http.client
import json
import urllib.parse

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
    
    # Preprocess data for faster searching
    # Create a combined dataset with platform information
    blinkit_processed = []
    for idx, row in blinkit_df.iterrows():
        if pd.notna(row['product_name']) and pd.notna(row['price']):
            product_name = str(row['product_name'])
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

            blinkit_processed.append({
                'product_name': product_name.lower(),
                'original_name': product_name,
                'platform': 'blinkit',
                'price': price,
                'mrp': mrp,
                'category': str(row.get('category', '')) if pd.notna(row.get('category')) else 'General',
                'index': idx
            })

    zepto_processed = []
    for idx, row in zepto_df.iterrows():
        if pd.notna(row['product_name']) and pd.notna(row['price']):
            product_name = str(row['product_name'])
            zepto_price = float(row['price']) / 100 if isinstance(row['price'], (int, float)) else float(row['price'])
            zepto_mrp = float(row['mrp']) / 100 if pd.notna(row['mrp']) and row['mrp'] > 0 else zepto_price

            zepto_processed.append({
                'product_name': product_name.lower(),
                'original_name': product_name,
                'platform': 'zepto',
                'price': zepto_price,
                'mrp': zepto_mrp,
                'category': str(row.get('category', '')) if pd.notna(row.get('category')) else 'General',
                'weightInGms': str(row.get('weightInGms', '')) + 'g' if pd.notna(row.get('weightInGms')) and row.get('weightInGms') != 0 else 'unit',
                'index': idx
            })

    # Combine all products
    all_products = blinkit_processed + zepto_processed
    print(f'Preprocessed {len(all_products)} products for fast searching')

except Exception as e:
    print(f'Error loading data: {e}')
    sys.exit(1)

def search_with_scrapingant(query: str):
    """
    Search using ScrapingAnt API as a fallback
    """
    try:
        # Map platforms to their search URLs
        platform_urls = {
            'blinkit': f'https://blinkit.com/s/?q={urllib.parse.quote(query)}',
            'zepto': f'https://www.zepto.com/search?query={urllib.parse.quote(query)}',
            'bigbasket': f'https://www.bigbasket.com/ps/?q={urllib.parse.quote(query)}',
            'instamart': f'https://www.swiggy.com/instamart/search?custom_back=true&query={urllib.parse.quote(query)}'
        }
        
        api_key = "749b046e3b0d4dc9a5569ce6f039f75b"
        all_products = []
        
        for platform, search_url in platform_urls.items():
            try:
                print(f"Scraping {platform} for '{query}'...")
                
                conn = http.client.HTTPSConnection("api.scrapingant.com")
                encoded_url = urllib.parse.quote(search_url, safe='')
                conn.request("GET", f"/v2/general?url={encoded_url}&x-api-key={api_key}")
                
                res = conn.getresponse()
                data = res.read()
                response_text = data.decode("utf-8")
                
                if res.status == 200:
                    response_json = json.loads(response_text)
                    
                    if 'content' in response_json:
                        html_content = response_json['content']
                        # For now, return a placeholder since parsing is complex
                        # In a real implementation, you'd parse the HTML to extract products
                        all_products.append({
                            'id': f"{platform}_scraped_{hash(query)}",
                            'name': f"Live search result for {query} on {platform}",
                            'price': 0.0,
                            'originalPrice': 0.0,
                            'unit': 'unit',
                            'image': 'https://via.placeholder.com/150x150',
                            'platform': platform,
                            'available': True,
                            'discount': '0%',
                            'query': query
                        })
                        
            except Exception as e:
                print(f"Error scraping {platform}: {e}")
                continue
        
        return all_products
        
    except Exception as e:
        print(f"Error in ScrapingAnt search: {e}")
        return []

@app.get('/')
def read_root():
    return {'message': 'Fresh Picks Pantry API is running!'}

@app.get('/api/search')
def search_products(
    q: str = Query(..., min_length=1, description="Search query for products")
):
    try:
        if not q or len(q.strip()) == 0:
            return {'results': []}

        query = q.strip().lower()

        # Fast search using preprocessed data
        filtered_products = []
        for product in all_products:
            if query in product['product_name']:
                filtered_products.append(product)
            # Also check if any word in the product name contains the query
            elif any(query in word for word in product['product_name'].split()):
                filtered_products.append(product)

        # If no products found in static dataset, try real-time scraping as fallback
        if not filtered_products:
            print(f"No products found in static dataset for '{query}', trying real-time scraping...")
            scraped_products = search_with_scrapingant(query)
            if scraped_products:
                return {'results': scraped_products}
            else:
                return {'results': []}

        # Group by product name to combine platforms
        product_groups = {}
        for product in filtered_products:
            name_key = product['product_name']
            if name_key not in product_groups:
                product_groups[name_key] = {
                    'id': f"combined_{len(product_groups)}",
                    'name': product['original_name'],
                    'description': product['category'],
                    'category': product['category'],
                    'image': 'https://via.placeholder.com/100x100',
                    'allPrices': [],
                    'price': product['price'],
                    'priceUnit': product.get('weightInGms', 'unit')
                }

            # Add price info
            product_groups[name_key]['allPrices'].append({
                'platform': product['platform'],
                'platform_name': product['platform'].title(),
                'price': product['price'],
                'mrp': product['mrp'],
                'available': True,
                'url': '#'
            })

        # Calculate best price for each product and format results
        results = []
        for product in product_groups.values():
            available_prices = [p['price'] for p in product['allPrices'] if p['available']]
            if available_prices:
                best_price = min(available_prices)
                product['bestPrice'] = best_price
            else:
                product['bestPrice'] = None

            results.append(product)

        # Sort by best price
        results.sort(key=lambda x: x['bestPrice'] or float('inf'))

        return {'results': results}
    except Exception as e:
        print(f'Error in search: {str(e)}')
        import traceback
        traceback.print_exc()
        return {'results': []}

if __name__ == '__main__':
    print('Starting server on port 8000...')
    uvicorn.run(app, host='0.0.0.0', port=8000, log_level='info')