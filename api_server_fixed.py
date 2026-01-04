from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import kagglehub
import pandas as pd
import uvicorn
import sys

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
        
        # Filter Blinkit data
        blinkit_results = blinkit_df[blinkit_df['product_name'].str.lower().str.contains(query, na=False)]
        
        # Filter Zepto data
        zepto_results = zepto_df[zepto_df['product_name'].str.lower().str.contains(query, na=False)]
        
        results = []
        
        # Dictionary to track products by name to merge platforms
        product_map = {}
        
        # Process Blinkit results
        for _, row in blinkit_results.iterrows():
            # Skip if price is NaN
            if pd.isna(row['price']):
                continue
                
            product_name = str(row['product_name']).lower() if pd.notna(row['product_name']) else ''
            if not product_name:
                continue
            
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
            
            # Check if product already exists in our map
            if product_name in product_map:
                # Add Blinkit price to existing product
                product_map[product_name]['allPrices'].append({
                    'platform': 'blinkit',
                    'platform_name': 'Blinkit',
                    'price': price,
                    'mrp': mrp,
                    'available': True,
                    'url': '#'
                })
            else:
                # Create new product entry
                product_info = {
                    'id': f'blinkit_{row.name}',
                    'name': str(row['product_name']) if pd.notna(row['product_name']) else '',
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
                product_map[product_name] = product_info
        
        # Process Zepto results
        for _, row in zepto_results.iterrows():
            # Skip if price is NaN
            if pd.isna(row['price']):
                continue
                
            product_name = str(row['product_name']).lower() if pd.notna(row['product_name']) else ''
            if not product_name:
                continue
            
            # Format price - Zepto prices are typically in cents, so divide by 100
            zepto_price = float(row['price']) / 100 if isinstance(row['price'], (int, float)) else float(row['price'])
            zepto_mrp = float(row['mrp']) / 100 if pd.notna(row['mrp']) and row['mrp'] > 0 else zepto_price
            
            # Check if product already exists in our map
            if product_name in product_map:
                # Check if this platform already exists for this product
                existing_platforms = [p['platform'] for p in product_map[product_name]['allPrices']]
                if 'zepto' not in existing_platforms:
                    # Add Zepto price to existing product
                    product_map[product_name]['allPrices'].append({
                        'platform': 'zepto',
                        'platform_name': 'Zepto',
                        'price': zepto_price,
                        'mrp': zepto_mrp,
                        'available': True,
                        'url': '#'
                    })
            else:
                # Create new product entry
                product_info = {
                    'id': f'zepto_{row.name}',
                    'name': str(row['product_name']) if pd.notna(row['product_name']) else '',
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
                product_map[product_name] = product_info
        
        # Convert the product map to a list
        results = list(product_map.values())
        
        # Calculate best price for each product
        for product in results:
            available_prices = [p for p in product['allPrices'] if p['available']]
            if available_prices:
                best_price = min(p['price'] for p in available_prices)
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

if __name__ == '__main__':
    print('Starting server on port 8000...')
    uvicorn.run(app, host='0.0.0.0', port=8000, log_level='info')