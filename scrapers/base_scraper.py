import aiohttp
import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import random
import time
import json

class BaseScraper(ABC):
    """Base class for all platform scrapers"""
    
    def __init__(self, platform_name: str, proxy_pool, store_mapper, scrapingant_api_key: Optional[str] = None):
        self.platform = platform_name
        self.proxy_pool = proxy_pool
        self.store_mapper = store_mapper
        self.scrapingant_api_key = scrapingant_api_key
        self.session = None
    
    @abstractmethod
    def build_url(self, query: str, latitude: float, longitude: float) -> str:
        """Build platform-specific search URL"""
        pass
    
    @abstractmethod
    def build_headers(self, latitude: float, longitude: float) -> Dict:
        """Build platform-specific headers"""
        pass
    
    @abstractmethod
    def build_cookies(self, latitude: float, longitude: float) -> Dict:
        """Build platform-specific cookies"""
        pass
    
    @abstractmethod
    def parse_products(self, html: str) -> List[Dict]:
        """Parse products from HTML response"""
        pass
    
    async def _fetch_with_scrapingant(self, url: str, latitude: float, longitude: float) -> str:
        """Fetch page using ScrapingAnt API"""
        if not self.scrapingant_api_key:
            raise ValueError("ScrapingAnt API key not provided.")

        if not self.session:
            self.session = aiohttp.ClientSession()

        # Geolocation spoofing JavaScript snippet
        js_snippet = (
            f"navigator.geolocation.getCurrentPosition = function(success) {{ "
            f"success({{coords: {{latitude: {latitude}, longitude: {longitude}}}}}); }};"
        )

        payload = {
            "url": url,
            "x-api-key": self.scrapingant_api_key,
            "browser": True,
            "proxy_type": "datacenter",
            "proxy_country": "IN",
            "return_page_source": True,
            "js_snippet": js_snippet
        }

        try:
            async with self.session.post(
                "https://api.scrapingant.com/v2/general",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=45) # Increased timeout for ScrapingAnt
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('content', '')
                else:
                    print(f"[{self.platform}] ScrapingAnt API HTTP {response.status} for {url}")
                    print(f"ScrapingAnt response: {await response.text()}")
                    return ""
        except Exception as e:
            print(f"[{self.platform}] Error fetching with ScrapingAnt for {url}: {e}")
            return ""

    async def scrape(self, query: str, latitude: float, longitude: float) -> List[Dict]:
        """Main scraping method with proxy rotation, using ScrapingAnt if key is provided"""
        url = self.build_url(query, latitude, longitude)
        
        html = ""
        if self.scrapingant_api_key:
            print(f"[{self.platform}] Scraping with ScrapingAnt for query: {query}")
            html = await self._fetch_with_scrapingant(url, latitude, longitude)
        else:
            print(f"[{self.platform}] Scraping directly for query: {query}")
            headers = self.build_headers(latitude, longitude)
            cookies = self.build_cookies(latitude, longitude)
            
            # Try with nearest proxy first
            proxy = self.proxy_pool.get_nearest_proxy(latitude, longitude)
            
            for attempt in range(3):  # Retry up to 3 times
                try:
                    html = await self.fetch_page(url, headers, cookies, proxy)
                    
                    if not html:
                        # Try without proxy
                        html = await self.fetch_page(url, headers, cookies)
                    
                    if not html or self.is_blocked(html):
                        print(f"[{self.platform}] Request blocked, rotating proxy...")
                        self.proxy_pool.mark_failed(proxy['url'] if proxy else 'no-proxy')
                        # Get a different proxy
                        proxy = self.proxy_pool.get_random_proxy()
                        await asyncio.sleep(2)  # Brief pause before retry
                        continue
                    break # Exit loop if successful
                except Exception as e:
                    print(f"[{self.platform}] Direct scrape attempt {attempt + 1} failed: {e}")
                    if attempt < 2:
                        await asyncio.sleep(2 ** attempt)
            
        if not html:
            print(f"[{self.platform}] Failed to retrieve HTML for query '{query}' after all attempts.")
            return []

        # Parse products
        products = self.parse_products(html)
        
        # Add platform-specific data
        for product in products:
            product['platform'] = self.platform
            # Get nearest store for this platform
            nearest_store = self.store_mapper.get_nearest_store(self.platform, latitude, longitude)
            if nearest_store:
                product['dark_store'] = nearest_store['id']
                product['store_distance_km'] = nearest_store['distance_km']
        
        # Validate prices
        valid_products = []
        for product in products:
            if 'price' in product and self.validate_price(product['price'], product.get('name', '')):
                valid_products.append(product)
        
        return valid_products
    
    def is_blocked(self, html: str) -> bool:
        """Check if request was blocked by anti-bot measures"""
        blocked_indicators = [
            'cloudflare',
            'access denied',
            'captcha',
            'unusual traffic',
            'blocked',
            'robot check',
            'verify you are human'
        ]
        
        html_lower = html.lower()
        return any(indicator in html_lower for indicator in blocked_indicators)
    
    def validate_price(self, price: float, product_name: str = "") -> bool:
        """Validate price is within reasonable bounds"""
        # Basic range check
        if price <= 0 or price > 50000:
            return False
        
        # Category-specific validation could be added here
        return True
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.close()
    
    def is_blocked(self, html: str) -> bool:
        """Check if request was blocked by anti-bot measures"""
        blocked_indicators = [
            'cloudflare',
            'access denied',
            'captcha',
            'unusual traffic',
            'blocked',
            'robot check',
            'verify you are human'
        ]
        
        html_lower = html.lower()
        return any(indicator in html_lower for indicator in blocked_indicators)
    
    def validate_price(self, price: float, product_name: str = "") -> bool:
        """Validate price is within reasonable bounds"""
        # Basic range check
        if price <= 0 or price > 50000:
            return False
        
        # Category-specific validation could be added here
        return True
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.close()