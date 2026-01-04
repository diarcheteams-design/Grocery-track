#!/usr/bin/env python3
import requests
import json
import sys
from typing import List, Dict

class BigBasketClient:
    def __init__(self):
        self.base_url = "https://www.bigbasket.com"
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Referer': 'https://www.bigbasket.com/',
        }
        self.bucket_id = '8'
    
    def search(self, query: str, page: int = 1) -> List[Dict]:
        try:
            url = f"{self.base_url}/listing-svc/v2/products"
            params = {
                'type': 'ps',
                'slug': query,
                'page': page,
                'bucket_id': self.bucket_id
            }
            response = self.session.get(url, headers=self.headers, params=params, timeout=10)
            if response.status_code == 200:
                return self._parse_products(response.json())
            return []
        except Exception as e:
            print(f"BigBasket error: {e}", file=sys.stderr)
            return []
    
    def _parse_products(self, data: Dict) -> List[Dict]:
        products = []
        try:
            tabs = data.get('tabs', [])
            for tab in tabs:
                items = tab.get('product_info', {}).get('products', [])
                for item in items:
                    pricing = item.get('pricing', {})
                    discount = pricing.get('discount', {})
                    prim_price = discount.get('prim_price', {})
                    availability = item.get('availability', {})
                    in_stock = availability.get('avail_status', '') == '001'
                    
                    products.append({
                        'platform': 'bigbasket',
                        'name': f"{item.get('brand', {}).get('name', '')} {item.get('desc', '')}".strip(),
                        'price': float(prim_price.get('sp', 0)),
                        'originalPrice': float(discount.get('mrp', 0)),
                        'unit': item.get('w', ''),
                        'image': item.get('images', [{}])[0].get('m', ''),
                        'available': in_stock,
                        'url': f"{self.base_url}{item.get('absolute_url', '')}"
                    })
        except Exception as e:
            print(f"BigBasket parse error: {e}", file=sys.stderr)
        return products

class SwiggyInstamartClient:
    def __init__(self):
        self.base_url = "https://www.swiggy.com"
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        self.lat = None
        self.lng = None
    
    def set_location(self, lat: float, lng: float):
        self.lat = lat
        self.lng = lng
    
    def search(self, query: str) -> List[Dict]:
        if not self.lat or not self.lng:
            return []
        try:
            url = f"{self.base_url}/api/instamart/search"
            params = {
                'pageOffset': '0',
                'ageConsent': 'false',
                'layoutId': '4987',
                'pageType': 'INSTAMART_SEARCH_PAGE'
            }
            payload = {
                'facets': {},
                'sortAttribute': '',
                'query': query,
                'searchConfig': {'lat': self.lat, 'lng': self.lng, 'nextOffset': '0'}
            }
            response = self.session.post(url, headers=self.headers, params=params, json=payload, timeout=10)
            if response.status_code == 200:
                return self._parse_products(response.json())
            return []
        except Exception as e:
            print(f"Swiggy error: {e}", file=sys.stderr)
            return []
    
    def _parse_products(self, data: Dict) -> List[Dict]:
        products = []
        try:
            cards = data.get('data', {}).get('cards', [])
            for card_wrapper in cards:
                card = card_wrapper.get('card', {}).get('card', {})
                items = card.get('gridElements', {}).get('infoWithStyle', {}).get('items', [])
                for item in items:
                    if not item.get('variations'):
                        continue
                    variation = item['variations'][0]
                    price_info = variation.get('price', {})
                    mrp = float(price_info.get('mrp', {}).get('units', 0))
                    offer_price = float(price_info.get('offerPrice', {}).get('units', 0))
                    imageIds = variation.get('imageIds', [])
                    
                    products.append({
                        'platform': 'instamart',
                        'name': f"{item.get('brand', '')} {item.get('displayName', '')}".strip(),
                        'price': offer_price,
                        'originalPrice': mrp,
                        'unit': variation.get('quantityDescription', ''),
                        'image': f"https://instamart-media-assets.swiggy.com/swiggy/image/upload/{imageIds[0]}" if imageIds else '',
                        'available': variation.get('inventory', {}).get('inStock', False),
                        'url': f"https://www.swiggy.com/instamart/item/{variation.get('skuId', '')}"
                    })
        except Exception as e:
            print(f"Swiggy parse error: {e}", file=sys.stderr)
        return products

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(json.dumps({"error": "Usage: python api_clients.py <platform> <query> <lat> <lng>"}))
        sys.exit(1)
    
    platform = sys.argv[1]
    query = sys.argv[2]
    lat = float(sys.argv[3]) if len(sys.argv) > 3 else 12.9716
    lng = float(sys.argv[4]) if len(sys.argv) > 4 else 77.5946
    
    if platform == "bigbasket":
        client = BigBasketClient()
        results = client.search(query)
    elif platform == "swiggy":
        client = SwiggyInstamartClient()
        client.set_location(lat, lng)
        results = client.search(query)
    else:
        results = []
    
    print(json.dumps(results))
