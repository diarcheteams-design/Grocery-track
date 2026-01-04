from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import kagglehub
import pandas as pd
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# Load the dataset once at startup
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

@app.get("/")
def read_root():
    return {"message": "Fresh Picks Pantry API is running!"}

@app.get("/api/search")
def search_products(q: str = ""):
    try:
        if not q or len(q.strip()) == 0:
            return {"results": []}
        
        query = q.strip().lower()
        
        # Filter Blinkit data
        blinkit_results = blinkit_df[blinkit_df['product_name'].str.lower().str.contains(query, na=False)]
        
        # Filter Zepto data
        zepto_results = zepto_df[zepto_df['product_name'].str.lower().str.contains(query, na=False)]
        
        results = []
        
        # Process Blinkit results
        for _, row in blinkit_results.iterrows():
            # Skip if price is NaN
            if pd.isna(row['price']):
                continue
                
            # Check if product already exists in results
            existing_product = None
            for result in results:
                if result['name'].lower() == str(row['product_name']).lower():
                    existing_product = result
                    break
            
            if existing_product:
                # Add Blinkit price to existing product
                existing_product['allPrices'].append({
                    'platform': 'blinkit',
                    'platform_name': 'Blinkit',
                    'price': float(row['price']),
                    'mrp': float(row['mrp']) if pd.notna(row['mrp']) else float(row['price']),
                    'available': True,
                    'url': '#'
                })
            else:
                product_info = {
                    'id': f"blinkit_{row.name}",
                    'name': str(row['product_name']) if pd.notna(row['product_name']) else '',
                    'description': str(row.get('category', '')) if pd.notna(row.get('category')) else '',
                    'price': float(row['price']),
                    'priceUnit': '',
                    'image': 'https://via.placeholder.com/100x100',
                    'category': str(row.get('category', '')) if pd.notna(row.get('category')) else 'General',
                    'bestPrice': float(row['price']),
                    'allPrices': [{
                        'platform': 'blinkit',
                        'platform_name': 'Blinkit',
                        'price': float(row['price']),
                        'mrp': float(row['mrp']) if pd.notna(row['mrp']) else float(row['price']),
                        'available': True,
                        'url': '#'
                    }]
                }
                results.append(product_info)
        
        # Process Zepto results
        for _, row in zepto_results.iterrows():
            # Skip if price is NaN
            if pd.isna(row['price']):
                continue
                
            # Check if product already exists in results
            existing_product = None
            for result in results:
                if result['name'].lower() == str(row['product_name']).lower():
                    existing_product = result
                    break
            
            if existing_product:
                # Add Zepto price to existing product if not already present
                platform_exists = any(p['platform'] == 'zepto' for p in existing_product['allPrices'])
                if not platform_exists:
                    existing_product['allPrices'].append({
                        'platform': 'zepto',
                        'platform_name': 'Zepto',
                        'price': float(row['price']),
                        'mrp': float(row['mrp']) if pd.notna(row['mrp']) and row['mrp'] > 0 else float(row['price']),
                        'available': True,  # Assuming all data is available
                        'url': '#'
                    })
            else:
                product_info = {
                    'id': f"zepto_{row.name}",
                    'name': str(row['product_name']) if pd.notna(row['product_name']) else '',
                    'description': str(row.get('category', '')) if pd.notna(row.get('category')) else '',
                    'price': float(row['price']),
                    'priceUnit': str(row.get('weightInGms', '')) + 'g' if pd.notna(row.get('weightInGms')) and row.get('weightInGms') != 0 else 'unit',
                    'image': 'https://via.placeholder.com/100x100',
                    'category': str(row.get('category', '')) if pd.notna(row.get('category')) else 'General',
                    'bestPrice': float(row['price']),
                    'allPrices': [{
                        'platform': 'zepto',
                        'platform_name': 'Zepto',
                        'price': float(row['price']),
                        'mrp': float(row['mrp']) if pd.notna(row['mrp']) and row['mrp'] > 0 else float(row['price']),
                        'available': True,  # Assuming all data is available
                        'url': '#'
                    }]
                }
                results.append(product_info)
        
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
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return {'results': []}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)