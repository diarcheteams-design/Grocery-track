import pandas as pd
import kagglehub
from supabase import create_client, Client
import os
from dotenv import load_dotenv
import logging
from typing import Dict, Any

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize Supabase client
supabase: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

def download_kaggle_datasets():
    """Download the Kaggle datasets"""
    logger.info("Downloading Blinkit dataset...")
    blinkit_path = kagglehub.dataset_download("tomtillo/blinkit-grocery-list-price-city-date")
    logger.info(f"Blinkit dataset downloaded to: {blinkit_path}")
    
    logger.info("Downloading Zepto dataset...")
    zepto_path = kagglehub.dataset_download("palvinder2006/zepto-inventory-dataset")
    logger.info(f"Zepto dataset downloaded to: {zepto_path}")
    
    return blinkit_path, zepto_path

def load_and_clean_data(blinkit_path: str, zepto_path: str):
    """Load and clean the datasets"""
    logger.info("Loading Blinkit data...")
    blinkit_df = pd.read_csv(f"{blinkit_path}/blinkit_retail.csv")
    
    # Rename columns to match our schema
    blinkit_df = blinkit_df.rename(columns={
        'Title': 'product_name',
        'Price_discount': 'price',
        'Price_original': 'mrp',
        'Tag': 'category'
    })
    
    # Clean and validate data
    blinkit_df = blinkit_df[['product_name', 'price', 'mrp', 'category']].dropna(subset=['product_name', 'price'])
    
    logger.info(f"Loaded {len(blinkit_df)} records from Blinkit")
    
    logger.info("Loading Zepto data...")
    zepto_df = pd.read_csv(f"{zepto_path}/zepto_v2.csv", encoding='latin-1')
    
    # Rename columns to match our schema
    zepto_df = zepto_df.rename(columns={
        'name': 'product_name',
        'discountedSellingPrice': 'price',
        'mrp': 'mrp',
        'Category': 'category'
    })
    
    # Clean and validate data
    zepto_df = zepto_df[['product_name', 'price', 'mrp', 'category']].dropna(subset=['product_name', 'price'])
    
    logger.info(f"Loaded {len(zepto_df)} records from Zepto")
    
    return blinkit_df, zepto_df

def clear_existing_data():
    """Clear existing data from the database"""
    logger.info("Clearing existing data...")
    try:
        # Delete all prices first (due to foreign key constraint)
        supabase.table('prices').delete().neq('id', 0).execute()
        # Then delete all products
        supabase.table('products').delete().neq('id', 0).execute()
        logger.info("Existing data cleared successfully")
    except Exception as e:
        logger.error(f"Error clearing existing data: {e}")
        raise

def insert_product(product_data: Dict[str, Any]) -> int:
    """Insert a product into the database or return existing product ID"""
    # Check if product already exists
    response = supabase.table('products').select('id').eq('name', product_data['name']).execute()
    
    if response.data:
        # Product already exists, return its ID
        return response.data[0]['id']
    else:
        # Insert new product
        response = supabase.table('products').insert(product_data).execute()
        return response.data[0]['id']

def process_and_insert_data(blinkit_df, zepto_df):
    """Process the dataframes and insert into Supabase"""
    logger.info("Processing and inserting Blinkit data...")
    
    # Process Blinkit data
    for idx, row in blinkit_df.iterrows():
        if pd.isna(row['product_name']) or pd.isna(row['price']):
            continue
            
        # Prepare product data
        product_data = {
            'name': str(row['product_name']),
            'brand': 'Unknown',  # Blinkit data doesn't have brand
            'category': str(row['category']) if not pd.isna(row['category']) else '',
            'unit': '',  # Blinkit data doesn't have unit
            'image_url': ''  # No image URL in dataset
        }
        
        # Insert product and get ID
        product_id = insert_product(product_data)
        
        # Insert price data
        price_data = {
            'product_id': product_id,
            'platform': 'blinkit',
            'price': float(row['price']),
            'mrp': float(row['mrp']) if not pd.isna(row['mrp']) else float(row['price']),
            'available': True
        }
        
        supabase.table('prices').insert(price_data).execute()
        
        if idx % 1000 == 0:  # Log progress every 1000 records
            logger.info(f"Processed {idx} Blinkit records...")
    
    logger.info("Processing and inserting Zepto data...")
    
    # Process Zepto data
    for idx, row in zepto_df.iterrows():
        if pd.isna(row['product_name']) or pd.isna(row['price']):
            continue
            
        # Prepare product data
        product_data = {
            'name': str(row['product_name']),
            'brand': 'Unknown',  # Zepto data doesn't have brand
            'category': str(row['category']) if not pd.isna(row['category']) else '',
            'unit': '',  # We can extract from weightInGms if available
            'image_url': ''  # No image URL in dataset
        }
        
        # Insert product and get ID
        product_id = insert_product(product_data)
        
        # Insert price data
        price_data = {
            'product_id': product_id,
            'platform': 'zepto',
            'price': float(row['price']),
            'mrp': float(row['mrp']) if not pd.isna(row['mrp']) and row['mrp'] > 0 else float(row['price']),
            'available': True  # Assuming all data is available
        }
        
        supabase.table('prices').insert(price_data).execute()
        
        if idx % 1000 == 0:  # Log progress every 1000 records
            logger.info(f"Processed {idx} Zepto records...")
    
    logger.info("All data inserted successfully!")

def main():
    """Main function to run the import process"""
    logger.info("Starting data import process...")
    
    try:
        # Download datasets
        blinkit_path, zepto_path = download_kaggle_datasets()
        
        # Load and clean data
        blinkit_df, zepto_df = load_and_clean_data(blinkit_path, zepto_path)
        
        # Clear existing data
        clear_existing_data()
        
        # Process and insert data
        process_and_insert_data(blinkit_df, zepto_df)
        
        logger.info("Data import completed successfully!")
        
    except Exception as e:
        logger.error(f"Error during data import: {e}")
        raise

if __name__ == "__main__":
    main()