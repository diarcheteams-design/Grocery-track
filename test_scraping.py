import http.client
import json
import urllib.parse
import time
from typing import List, Dict

def scrape_product_with_scrapingant(query: str, platform: str) -> List[Dict]:
    """
    Scrape product data using ScrapingAnt API
    """
    # Map platform to its search URL
    platform_urls = {
        'blinkit': f'https://blinkit.com/s/?q={urllib.parse.quote(query)}',
        'zepto': f'https://www.zepto.com/search?query={urllib.parse.quote(query)}',
        'bigbasket': f'https://www.bigbasket.com/ps/?q={urllib.parse.quote(query)}',
        'instamart': f'https://www.swiggy.com/instamart/search?custom_back=true&query={urllib.parse.quote(query)}'
    }

    if platform not in platform_urls:
        print(f"Unsupported platform: {platform}")
        return []

    search_url = platform_urls[platform]
    api_key = "749b046e3b0d4dc9a5569ce6f039f75b"

    try:
        print(f"Scraping {platform} for '{query}'...")
        print(f"URL: {search_url}")

        conn = http.client.HTTPSConnection("api.scrapingant.com")
        encoded_url = urllib.parse.quote(search_url, safe='')

        # Try with proper headers
        headers = {
            'Content-Type': 'application/json'
        }

        conn.request("GET", f"/v2/general?url={encoded_url}&x-api-key={api_key}", headers=headers)

        res = conn.getresponse()
        data = res.read()
        response_text = data.decode("utf-8")

        print(f"Response status: {res.status}")
        print(f"Response headers: {dict(res.getheaders())}")
        print(f"Response length: {len(response_text)}")

        if res.status == 200:
            try:
                response_json = json.loads(response_text)

                # Check if the response contains content (ScrapingAnt returns HTML in 'content' field)
                if 'content' in response_json:
                    html_content = response_json['content']
                    print(f"Successfully retrieved content from {platform} for '{query}'")
                    print(f"Content length: {len(html_content)} characters")

                    # Parse the HTML content to extract product information
                    products = parse_products_from_html(html_content, platform, query)
                    print(f"Found {len(products)} products from {platform}")
                    return products
                elif 'status' in response_json and response_json['status'] == 'error':
                    print(f"ScrapingAnt error for {platform}: {response_json.get('error', 'Unknown error')}")
                    return []
                else:
                    print(f"Unexpected response format from {platform}")
                    print(f"Response: {response_json}")
                    return []
            except json.JSONDecodeError:
                # The response might be HTML directly instead of JSON with content field
                # This can happen if the page was returned directly
                print(f"Response appears to be HTML content directly from {platform}")
                print(f"Content length: {len(response_text)} characters")

                # Try to parse the response_text as HTML directly
                products = parse_products_from_html(response_text, platform, query)
                print(f"Found {len(products)} products from {platform}")
                return products
        else:
            print(f"HTTP Error {res.status} from ScrapingAnt for {platform}: {response_text[:200]}...")
            return []

    except Exception as e:
        print(f"Error scraping {platform} for '{query}': {e}")
        import traceback
        traceback.print_exc()
        return []

def parse_products_from_html(html_content: str, platform: str, query: str) -> List[Dict]:
    """
    Parse product information from HTML content
    Optimized for speed using regex instead of BeautifulSoup
    """
    import re

    products = []

    # Limit the HTML content to first 20000 characters for performance
    limited_html = html_content[:20000]

    # Look for product containers using regex for speed
    # This is a simplified approach - in a real implementation, you'd have more specific selectors
    if platform == 'blinkit':
        # Look for product containers in Blinkit
        product_pattern = r'<div[^>]*data-testid="product-card"[^>]*>.*?</div>'
        product_matches = re.findall(product_pattern, limited_html, re.DOTALL | re.IGNORECASE)
    elif platform == 'zepto':
        # Look for product containers in Zepto
        product_pattern = r'<div[^>]*class="[^"]*ProductCard[^"]*"[^>]*>.*?</div>'
        product_matches = re.findall(product_pattern, limited_html, re.DOTALL | re.IGNORECASE)
    elif platform == 'bigbasket':
        # Look for product containers in BigBasket
        product_pattern = r'<div[^>]*class="[^"]*product[^"]*"[^>]*>.*?</div>'
        product_matches = re.findall(product_pattern, limited_html, re.DOTALL | re.IGNORECASE)
    elif platform == 'instamart':
        # Look for product containers in Instamart
        product_pattern = r'<div[^>]*class="[^"]*ProductCard[^"]*"[^>]*>.*?</div>'
        product_matches = re.findall(product_pattern, limited_html, re.DOTALL | re.IGNORECASE)
    else:
        # Generic search for product containers
        product_pattern = r'<div[^>]*class="[^"]*(?:product|item|card)[^"]*"[^>]*>.*?</div>'
        product_matches = re.findall(product_pattern, limited_html, re.DOTALL | re.IGNORECASE)

    print(f"Found {len(product_matches)} potential product containers in {platform}")

    # Limit to first few matches for speed
    for match in product_matches[:3]:  # Only check first 3 for speed
        try:
            # Extract name using regex - look for text that contains the query
            name_pattern = r'>([^<]*' + re.escape(query) + r'[^<]*)'
            name_match = re.search(name_pattern, match, re.IGNORECASE)

            if name_match:
                name = name_match.group(1).strip()

                # Extract price using regex
                price_pattern = r'(?:₹|Rs\.?|Rs|INR)?\s*([\d,]+\.?\d*)'
                price_match = re.search(price_pattern, match, re.IGNORECASE)

                if price_match:
                    price = float(price_match.group(1).replace(',', ''))
                else:
                    price = 0.0

                if name:  # Only add if we found a name
                    product = {
                        'platform': platform,
                        'name': name[:100] if name else '',  # Limit length
                        'price': price,
                        'query': query,
                        'available': True
                    }
                    products.append(product)

        except Exception:
            continue  # Skip on error for speed

    return products

def search_products_real_time(query: str) -> List[Dict]:
    """
    Search for products across all platforms using real-time scraping
    """
    platforms = ['blinkit', 'zepto', 'bigbasket', 'instamart']
    all_products = []
    
    for platform in platforms:
        products = scrape_product_with_scrapingant(query, platform)
        all_products.extend(products)
    
    return all_products

if __name__ == "__main__":
    # Test the scraping functionality
    test_queries = ['milk', 'curd', 'potato']
    
    for query in test_queries:
        print(f"\n{'='*50}")
        print(f"Testing search for: {query}")
        print(f"{'='*50}")
        
        products = search_products_real_time(query)
        
        print(f"\nTotal products found for '{query}': {len(products)}")
        
        for i, product in enumerate(products[:5], 1):  # Show first 5 products
            print(f"{i}. {product['platform'].title()}: {product['name'][:50]}... - ₹{product['price']}")
        
        if len(products) > 5:
            print(f"... and {len(products) - 5} more products")