import http.client
import json
import urllib.parse
import time
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import re

class RealTimeScraper:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.platform_urls = {
            'blinkit': 'https://blinkit.com/s/?q=',
            'zepto': 'https://www.zepto.com/search?query=',
            'bigbasket': 'https://www.bigbasket.com/ps/?q=',
            'instamart': 'https://www.swiggy.com/instamart/search?custom_back=true&query='
        }

    def scrape_product(self, query: str, platform: str) -> List[Dict]:
        """
        Scrape product data using ScrapingAnt API
        """
        if platform not in self.platform_urls:
            print(f"Unsupported platform: {platform}")
            return []
        
        search_url = self.platform_urls[platform] + urllib.parse.quote(query)
        
        try:
            print(f"Scraping {platform} for '{query}'...")
            
            conn = http.client.HTTPSConnection("api.scrapingant.com")
            encoded_url = urllib.parse.quote(search_url, safe='')
            conn.request("GET", f"/v2/general?url={encoded_url}&x-api-key={self.api_key}")
            
            res = conn.getresponse()
            data = res.read()
            response_text = data.decode("utf-8")
            
            if res.status == 200:
                try:
                    response_json = json.loads(response_text)
                    
                    if 'content' in response_json:
                        html_content = response_json['content']
                        print(f"Successfully retrieved content from {platform} for '{query}'")
                        products = self.parse_products_from_html(html_content, platform, query)
                        print(f"Found {len(products)} products from {platform}")
                        return products
                    else:
                        print(f"No content in response from {platform}")
                        return []
                except json.JSONDecodeError:
                    print(f"Invalid JSON response from {platform}")
                    return []
            else:
                print(f"HTTP Error {res.status} from ScrapingAnt for {platform}")
                return []
                
        except Exception as e:
            print(f"Error scraping {platform} for '{query}': {e}")
            return []

    def parse_products_from_html(self, html_content: str, platform: str, query: str) -> List[Dict]:
        """
        Parse product information from HTML content
        """
        products = []
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Platform-specific selectors
        product_selectors = {
            'blinkit': {
                'container': '[data-testid="product-card"]',
                'name': '.Product__ProductName',
                'price': '.Product__UpdatedPrice',
                'original_price': '.Product__MrpText',
                'image': 'img.ProductImage__Image'
            },
            'zepto': {
                'container': '[data-testid="product-card"]',
                'name': '[data-testid="product-title"]',
                'price': '[data-testid="product-price"]',
                'original_price': '[data-testid="product-mrp"]',
                'image': 'img'
            },
            'bigbasket': {
                'container': '.product',
                'name': '.product-title',
                'price': '.discnt-price',
                'original_price': '.actual-price',
                'image': '.product-image img'
            },
            'instamart': {
                'container': '[data-testid="product-card"]',
                'name': '[data-testid="product-name"]',
                'price': '[data-testid="product-price"]',
                'original_price': '[data-testid="product-mrp"]',
                'image': 'img'
            }
        }
        
        selectors = product_selectors.get(platform, product_selectors['zepto'])
        
        # Find product containers
        containers = soup.select(selectors['container'])
        
        print(f"Found {len(containers)} product containers in {platform}")
        
        for container in containers[:10]:  # Limit to first 10 products
            try:
                # Extract product details
                name_elem = container.select_one(selectors['name'])
                price_elem = container.select_one(selectors['price'])
                original_price_elem = container.select_one(selectors['original_price'])
                image_elem = container.select_one(selectors['image'])
                
                name = name_elem.get_text(strip=True) if name_elem else None
                price_text = price_elem.get_text(strip=True) if price_elem else None
                original_price_text = original_price_elem.get_text(strip=True) if original_price_elem else None
                image_url = image_elem.get('src') if image_elem else None
                
                if name and price_text:
                    # Extract numeric price value
                    price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
                    original_price_match = re.search(r'[\d,]+\.?\d*', original_price_text.replace(',', '')) if original_price_text else None
                    
                    price = float(price_match.group()) if price_match else 0.0
                    original_price = float(original_price_match.group()) if original_price_match else price
                    
                    # Calculate discount
                    discount = 0
                    if original_price > price and original_price > 0:
                        discount = ((original_price - price) / original_price) * 100
                    
                    product = {
                        'platform': platform,
                        'name': name,
                        'price': price,
                        'original_price': original_price,
                        'discount': f"{discount:.0f}%" if discount > 0 else "0%",
                        'image_url': image_url,
                        'query': query,
                        'available': True
                    }
                    
                    products.append(product)
                    
            except Exception as e:
                print(f"Error parsing product: {e}")
                continue
        
        return products

    def search_all_platforms(self, query: str) -> List[Dict]:
        """
        Search for products across all platforms
        """
        all_products = []
        platforms = list(self.platform_urls.keys())
        
        for platform in platforms:
            products = self.scrape_product(query, platform)
            all_products.extend(products)
        
        return all_products

# Example usage
if __name__ == "__main__":
    # Initialize scraper with the API key
    scraper = RealTimeScraper("749b046e3b0d4dc9a5569ce6f039f75b")
    
    # Test searches
    test_queries = ['milk', 'curd', 'potato']
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Searching for: {query}")
        print(f"{'='*60}")
        
        products = scraper.search_all_platforms(query)
        
        print(f"\nTotal products found for '{query}': {len(products)}")
        
        # Display first 5 products
        for i, product in enumerate(products[:5], 1):
            print(f"{i}. {product['platform'].title()}: {product['name'][:50]}... - ₹{product['price']} ({product['discount']} off)")
        
        if len(products) > 5:
            print(f"... and {len(products) - 5} more products")