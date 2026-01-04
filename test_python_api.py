import requests
import json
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
    
    def search(self, query: str, bucket_id: str = '1') -> List[Dict]:
        try:
            url = f"{self.base_url}/listing-svc/v2/products"
            params = {
                'type': 'ps',
                'slug': query,
                'page': 1,
                'bucket_id': bucket_id
            }
            response = self.session.get(url, headers=self.headers, params=params, timeout=10)
            print(f"BB Status: {response.status_code}")
            if response.status_code == 200:
                return response.json()
            return {"error": response.status_code, "text": response.text[:200]}
        except Exception as e:
            return {"error": str(e)}

class SwiggyInstamartClient:
    def __init__(self):
        self.base_url = "https://www.swiggy.com"
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
    
    def search(self, query: str, lat: float, lng: float) -> List[Dict]:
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
                'searchConfig': {'lat': lat, 'lng': lng, 'nextOffset': '0'}
            }
            response = self.session.post(url, headers=self.headers, params=params, json=payload, timeout=10)
            print(f"Swiggy Status: {response.status_code}")
            if response.status_code == 200:
                return response.json()
            return {"error": response.status_code, "text": response.text[:200]}
        except Exception as e:
            return {"error": str(e)}

if __name__ == "__main__":
    bb = BigBasketClient()
    print("Testing BB...")
    print(json.dumps(bb.search("milk"), indent=2)[:500])
    
    swiggy = SwiggyInstamartClient()
    print("\nTesting Swiggy...")
    print(json.dumps(swiggy.search("milk", 12.9716, 77.5946), indent=2)[:500])
