from scrapers.base_scraper import BaseScraper
from bs4 import BeautifulSoup
import re
from urllib.parse import quote
from typing import List, Dict, Optional
import time

class BigBasketScraper(BaseScraper):
    """Scraper for BigBasket"""
    
    def __init__(self, proxy_pool, store_mapper, scrapingant_api_key: Optional[str] = None):
        super().__init__('bigbasket', proxy_pool, store_mapper, scrapingant_api_key)
        self.base_url = 'https://www.bigbasket.com'
    
    def build_url(self, query: str, latitude: float, longitude: float) -> str:
        """Build BigBasket search URL"""
        # BigBasket might use URL parameters for location or rely on browser geolocation
        # For now, we'll just use the query. Location will be spoofed by ScrapingAnt.
        return f"{self.base_url}/ps/?q={quote(query)}"
    
    def build_headers(self, latitude: float, longitude: float) -> Dict:
        """Build headers for BigBasket requests (can be empty if ScrapingAnt spoofs)"""
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36'
        }
    
    def build_cookies(self, latitude: float, longitude: float) -> Dict:
        """Build cookies for BigBasket requests (can be empty if ScrapingAnt spoofs)"""
        return {}
    
    def parse_products(self, html: str) -> List[Dict]:
        """Parse products from BigBasket HTML using specific selectors"""
        soup = BeautifulSoup(html, 'html.parser')
        products = []
        
        # Specific BigBasket selectors from system overview
        product_card_selector = 'div._2BqgO'
        image_selector = 'img.Image___Img'
        name_selector = 'a.Title___StyledLink'
        price_selector = 'span.Label___StyledLabel2'
        original_price_selector = 'span.Label___StyledLabel3'
        unit_selector = 'div.ProductInfo___Weight'
        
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
                print(f"BigBasket parsing error: {e}")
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