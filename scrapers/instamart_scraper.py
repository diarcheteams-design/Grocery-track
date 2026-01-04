from scrapers.base_scraper import BaseScraper
from bs4 import BeautifulSoup
import re
from urllib.parse import quote
from typing import List, Dict, Optional
import time

class InstamartScraper(BaseScraper):
    """Scraper for Swiggy Instamart"""
    
    def __init__(self, proxy_pool, store_mapper, scrapingant_api_key: Optional[str] = None):
        super().__init__('instamart', proxy_pool, store_mapper, scrapingant_api_key)
        self.base_url = 'https://www.swiggy.com/instamart'
    
    def build_url(self, query: str, latitude: float, longitude: float) -> str:
        """Build Instamart search URL"""
        # Instamart might use URL parameters for location or rely on browser geolocation
        # For now, we'll just use the query. Location will be spoofed by ScrapingAnt.
        return f"{self.base_url}/search?custom_back=true&query={quote(query)}"
    
    def parse_products(self, html: str) -> List[Dict]:
        """Parse products from Instamart HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        products = []
        
        # Look for product containers (selectors may vary)
        product_containers = soup.select('div[data-testid*="product"], div[class*="product"], [class*="item-container"]')
        
        for container in product_containers[:20]:  # Limit to first 20 products
            try:
                # Extract product name
                name_element = (
                    container.select_one('[class*="item-name"]') or 
                    container.select_one('[class*="product-title"]') or 
                    container.select_one('h3') or 
                    container.select_one('h4') or
                    container.select_one('[data-testid*="title"]')
                )
                
                if not name_element:
                    continue
                
                name = name_element.get_text(strip=True)
                if not name:
                    continue
                
                # Extract price
                price_element = (
                    container.select_one('[class*="price"]') or 
                    container.select_one('[class*="amount"]') or 
                    container.select_one('[data-testid*="price"]')
                )
                
                if not price_element:
                    continue
                
                price_text = price_element.get_text(strip=True)
                
                # Extract numerical price
                price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace(',', ''))
                if not price_match:
                    continue
                
                try:
                    price = float(price_match.group())
                except ValueError:
                    continue
                
                # Extract image
                img_element = container.select_one('img')
                image_url = img_element.get('data-src', '') or img_element.get('src', '') if img_element else ''
                
                # Check availability
                unavailable_element = container.select_one('.out-of-stock, [class*="unavailable"], [data-unavailable="true"]')
                available = unavailable_element is None
                
                products.append({
                    'name': name,
                    'price': price,
                    'image': image_url,
                    'available': available,
                    'brand': self.extract_brand(name)
                })
                
            except Exception as e:
                print(f"Instamart parsing error: {e}")
                continue
        
        return products
    
    def extract_brand(self, name: str) -> str:
        """Extract brand from product name"""
        name_lower = name.lower()
        
        # Common Indian grocery brands
        brands = [
            'Amul', 'Nandini', 'Mother Dairy', 'Heritage', 'Britannia', 
            'Parle', 'Nestle', 'Tata', 'ITC', 'Patanjali', 'Haldiram', 
            'Bingo', 'Lays', 'Coca Cola', 'Pepsi', 'Sprite', 'Thums Up',
            'Reliance', 'BigBasket', 'Zepto', 'Blinkit', 'Swiggy'
        ]
        
        for brand in brands:
            if brand.lower() in name_lower:
                return brand
        
        # Return first word as brand if no known brand found
        words = name.split()
        return words[0] if words else 'Generic'