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
    'Price_original': 'mrp'
})

print("Loading Zepto data...")
zepto_path = kagglehub.dataset_download("palvinder2006/zepto-inventory-dataset")
zepto_df = pd.read_csv(f"{zepto_path}/zepto_v2.csv", encoding='latin-1')

# Rename Zepto columns to match expected format
zepto_df = zepto_df.rename(columns={
    'name': 'product_name',
    'discountedSellingPrice': 'price',
    'mrp': 'mrp'
})

@app.get("/api/search")
def search_products(q: str):
    try:
        query = q.lower()
        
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
                
            product_info = {
                'id': f"blinkit_{row.name}",
                'name': str(row['product_name']) if pd.notna(row['product_name']) else '',
                'brand': 'Unknown',
                'category': str(row.get('Tag', '')) if pd.notna(row.get('Tag')) else '',
                'unit': '',
                'image_url': 'https://via.placeholder.com/100x100',
                'prices': [{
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
                
            product_info = {
                'id': f"zepto_{row.name}",
                'name': str(row['product_name']) if pd.notna(row['product_name']) else '',
                'brand': 'Unknown',
                'category': str(row.get('Category', '')) if pd.notna(row.get('Category')) else '',
                'unit': str(row.get('weightInGms', '')) + 'g' if pd.notna(row.get('weightInGms')) and row.get('weightInGms') != 0 else '',
                'image_url': 'https://via.placeholder.com/100x100',
                'prices': [{
                    'platform': 'zepto',
                    'platform_name': 'Zepto',
                    'price': float(row['price']),
                    'mrp': float(row['mrp']) if pd.notna(row['mrp']) and row['mrp'] > 0 else float(row['price']),
                    'available': not bool(row.get('outOfStock', False)),
                    'url': '#'
                }]
            }
            results.append(product_info)
        
        # Calculate best price for each product
        for product in results:
            available_prices = [p for p in product['prices'] if p['available']]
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

@app.get("/")
def root():
    return {"message": "API is running!"}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)