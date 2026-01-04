import pandas as pd
from supabase import create_client
import os
from dotenv import load_dotenv
import kagglehub
from kagglehub import KaggleDatasetAdapter

load_dotenv()

# Supabase connection
supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

# Clear existing data
print("Clearing existing data...")
supabase.table('prices').delete().neq('id', 0).execute()
supabase.table('products').delete().neq('id', 0).execute()

# Import Blinkit data
print("Importing Blinkit data...")
blinkit_df = kagglehub.load_dataset(
    KaggleDatasetAdapter.PANDAS,
    "tomtillo/blinkit-grocery-list-price-city-date",
    file_path="blinkit_data.csv"
)

for _, row in blinkit_df.iterrows():
    # Insert product
    product = supabase.table('products').insert({
        'name': row['product_name'],
        'brand': row.get('brand', ''),
        'category': row.get('category', ''),
        'unit': row.get('unit', '')
    }).execute()
    
    product_id = product.data[0]['id']
    
    # Insert price
    supabase.table('prices').insert({
        'product_id': product_id,
        'platform': 'blinkit',
        'price': float(row['price']),
        'mrp': float(row.get('mrp', row['price'])),
        'available': True
    }).execute()

# Import Zepto data
print("Importing Zepto data...")
zepto_df = kagglehub.load_dataset(
    KaggleDatasetAdapter.PANDAS,
    "palvinder2006/zepto-inventory-dataset",
    file_path="zepto_inventory.csv"
)

for _, row in zepto_df.iterrows():
    # Check if product exists
    existing = supabase.table('products').select('id').eq('name', row['product_name']).execute()
    
    if existing.data:
        product_id = existing.data[0]['id']
    else:
        # Insert new product
        product = supabase.table('products').insert({
            'name': row['product_name'],
            'brand': row.get('brand', ''),
            'category': row.get('category', '')
        }).execute()
        product_id = product.data[0]['id']
    
    # Insert Zepto price
    supabase.table('prices').insert({
        'product_id': product_id,
        'platform': 'zepto',
        'price': float(row['price']),
        'available': True
    }).execute()

print("Import complete!")
