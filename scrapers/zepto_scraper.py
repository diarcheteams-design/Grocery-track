from scrapers.base_scraper import BaseScraper
from bs4 import BeautifulSoup
import re
from urllib.parse import quote
from typing import List, Dict, Optional
import time

class ZeptoScraper(BaseScraper):
    """Scraper for Zepto"""
    
    def __init__(self, proxy_pool, store_mapper, scrapingant_api_key: Optional[str] = None):
        super().__init__('zepto', proxy_pool, store_mapper, scrapingant_api_key)
        self.base_url = 'https://www.zepto.com'
    
    def build_url(self, query: str, latitude: float, longitude: float) -> str:
        """Build Zepto search URL"""
        # Zepto might use URL parameters for location or rely on browser geolocation
        # For now, we'll just use the query. Location will be spoofed by ScrapingAnt.
        return f"{self.base_url}/search?query={quote(query)}"
    
    def parse_products(self, html: str) -> List[Dict]:
        """Parse products from Zepto HTML using specific selectors"""
        soup = BeautifulSoup(html, 'html.parser')
        products = []
        
        # Specific Zepto selectors from system overview
        product_card_selector = 'div.product-card'
        image_selector = 'img[alt*="product"]'
        name_selector = 'h4.product-title'
        price_selector = 'span.selling-price'
        original_price_selector = 'span.mrp'
        unit_selector = 'span.quantity'
        
        product_containers = soup.select(product_card_selector)
        
        for container in product_containers:
            try:
                name_element = container.select_one(name_selector)
                price_element = container.select_one(price_selector)
                original_price_element = container.select_one(original_price_selector)
                unit_element = container.select_one(unit_selector)
                image_element = container.select_one(image_selector)

                name = name_element.get_text(strip=True) if name_element else None
                price_text = price_element.get_text(strip=True) if price_element else None
                original_price_text = original_price_element.get_text(strip=True) if original_price_element else None
                unit = unit_element.get_text(strip=True) if unit_element else None
                image_url = image_element.get('src') if image_element else None

                if not all([name, price_text, unit, image_url]):
                    continue

                price = float(re.search(r'[\d.]+', price_text.replace(',', '')).group()) if re.search(r'[\d.]+', price_text.replace(',', '')) else 0.0
                original_price = float(re.search(r'[\d.]+', original_price_text.replace(',', '')).group()) if original_price_text and re.search(r'[\d.]+', original_price_text.replace(',', '')) else price

                discount = self._calculate_discount(price, original_price)
                
                products.append({
                    'platform': self.platform,
                    'image': image_url,
                    'name': name,
                    'price': price,
                    'originalPrice': original_price,
                    'unit': unit,
                    'discount': discount,
                    'timestamp': int(time.time() * 1000) # Milliseconds
                })
                
            except Exception as e:
                print(f"Zepto parsing error: {e}")
                continue
        
        return products
    
    def _calculate_discount(self, price: float, original_price: float) -> str:
        """Calculate discount percentage"""
        if original_price > price and original_price > 0:
            discount_percent = ((original_price - price) / original_price) * 100
            return f"{discount_percent:.0f}%"
        return "0%"
    
    def extract_brand(self, name: str) -> str:
        """Extract brand from product name"""
        name_lower = name.lower()
        
        # Common Indian grocery brands
        brands = [
            'Amul', 'Nandini', 'Mother Dairy', 'Heritage', 'Britannia', 
            'Parle', 'Nestle', 'Tata', 'ITC', 'Patanjali', 'Haldiram', 
            'Bingo', 'Lays', 'Coca Cola', 'Pepsi', 'Sprite', 'Thums Up',
            'Reliance', 'BigBasket', 'Zepto', 'Blinkit'
        ]
        
        for brand in brands:
            if brand.lower() in name_lower:
                return brand
        
        # Return first word as brand if no known brand found
        words = name.split()
        return words[0] if words else 'Generic'