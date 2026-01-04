import aiohttp
import asyncio
from bs4 import BeautifulSoup
import re
from typing import List, Dict
from urllib.parse import quote

# Import browser scraper as fallback
from .browser_scraper import scrape_blinkit_browser, scrape_zepto_browser, scrape_bigbasket_browser, scrape_instamart_browser

# User agents to rotate
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1'
]

async def fetch_page(url: str, headers: dict) -> str:
    """Fetch page HTML with retry logic"""
    async with aiohttp.ClientSession() as session:
        for attempt in range(2):
            try:
                async with session.get(url, headers=headers, timeout=15) as response:
                    if response.status == 200:
                        return await response.text()
                    elif response.status == 403 or response.status == 404:
                        # If we get blocked, return empty string to trigger browser fallback
                        return ""
            except Exception as e:
                if attempt == 1:
                    print(f"Error fetching {url}: {e}")
                    return ""
                await asyncio.sleep(2)
    return ""

async def scrape_blinkit(query: str, lat: float, lon: float) -> List[dict]:
    """Scrape Blinkit with simple HTTP, fallback to browser"""
    search_url = f"https://blinkit.com/s/?q={quote(query)}"
    headers = {
        'User-Agent': USER_AGENTS[0],
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
        'Referer': 'https://blinkit.com/',
    }

    try:
        html = await fetch_page(search_url, headers)

        if not html or "cloudflare" in html.lower() or "access denied" in html.lower() or "blocked" in html.lower():
            print("Blinkit blocked by Cloudflare, switching to browser automation")
            # Fallback to browser automation
            return scrape_blinkit_browser(query, lat, lon)

        # Parse with BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')

        # Look for product containers (adjust selectors based on actual HTML)
        products = []

        # Example parsing - this would be adjusted based on actual HTML structure
        product_elements = soup.select('div[data-testid*="product"], div[class*="Product"], article')

        for element in product_elements[:10]:  # Limit to first 10 products
            try:
                # Extract name
                name_elem = element.select_one('h3, [class*="name"], [data-testid*="title"]')
                name = name_elem.get_text(strip=True) if name_elem else "Unknown Product"

                # Extract price
                price_elem = element.select_one('[class*="price"], [data-testid*="price"]')
                price_text = price_elem.get_text(strip=True) if price_elem else ""

                # Extract price number
                if price_text:
                    price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace(',', ''))
                    if price_match:
                        price = float(price_match.group())
                    else:
                        continue  # Skip if no price found
                else:
                    continue  # Skip if no price text

                products.append({
                    'name': name,
                    'price': price,
                    'brand': extract_brand(name),
                    'platform': 'blinkit',
                    'available': True
                })
            except:
                continue  # Skip if parsing fails

        return products

    except Exception as e:
        print(f"Blinkit error: {e}")
        # If HTTP fails, try browser automation
        return scrape_blinkit_browser(query, lat, lon)

async def scrape_zepto(query: str, lat: float, lon: float) -> List[dict]:
    """Scrape Zepto with simple HTTP, fallback to browser"""
    search_url = f"https://www.zepto.com/search?query={quote(query)}"
    headers = {
        'User-Agent': USER_AGENTS[1],
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
        'Referer': 'https://www.zepto.com/',
    }

    try:
        html = await fetch_page(search_url, headers)

        if not html or "cloudflare" in html.lower() or "access denied" in html.lower() or "blocked" in html.lower():
            print("Zepto blocked by Cloudflare, switching to browser automation")
            # Fallback to browser automation
            return scrape_zepto_browser(query, lat, lon)

        # Parse with BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')

        products = []

        # Example parsing
        product_elements = soup.select('div[data-testid*="product"], div[class*="product"]')

        for element in product_elements[:10]:
            try:
                name_elem = element.select_one('h3, [class*="name"]')
                name = name_elem.get_text(strip=True) if name_elem else "Unknown Product"

                price_elem = element.select_one('[class*="price"]')
                price_text = price_elem.get_text(strip=True) if price_elem else ""

                if price_text:
                    price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace(',', ''))
                    if price_match:
                        price = float(price_match.group())
                    else:
                        continue
                else:
                    continue

                products.append({
                    'name': name,
                    'price': price,
                    'brand': extract_brand(name),
                    'platform': 'zepto',
                    'available': True
                })
            except:
                continue

        return products

    except Exception as e:
        print(f"Zepto error: {e}")
        # If HTTP fails, try browser automation
        return scrape_zepto_browser(query, lat, lon)

async def scrape_bigbasket(query: str, lat: float, lon: float) -> List[dict]:
    """Scrape BigBasket with simple HTTP, fallback to browser"""
    search_url = f"https://www.bigbasket.com/pc/?q={quote(query)}"
    headers = {
        'User-Agent': USER_AGENTS[2],
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    }

    try:
        html = await fetch_page(search_url, headers)

        if not html or "cloudflare" in html.lower() or "access denied" in html.lower() or "blocked" in html.lower():
            print("BigBasket blocked by Cloudflare, switching to browser automation")
            # Fallback to browser automation
            return scrape_bigbasket_browser(query, lat, lon)

        soup = BeautifulSoup(html, 'html.parser')
        products = []

        # Example parsing
        product_elements = soup.select('div[data-testid*="product"], div[class*="product"]')

        for element in product_elements[:10]:
            try:
                name_elem = element.select_one('h3, [class*="name"]')
                name = name_elem.get_text(strip=True) if name_elem else "Unknown Product"

                price_elem = element.select_one('[class*="price"]')
                price_text = price_elem.get_text(strip=True) if price_elem else ""

                if price_text:
                    price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace(',', ''))
                    if price_match:
                        price = float(price_match.group())
                    else:
                        continue
                else:
                    continue

                products.append({
                    'name': name,
                    'price': price,
                    'brand': extract_brand(name),
                    'platform': 'bigbasket',
                    'available': True
                })
            except:
                continue

        return products

    except Exception as e:
        print(f"BigBasket error: {e}")
        # If HTTP fails, try browser automation
        return scrape_bigbasket_browser(query, lat, lon)

async def scrape_instamart(query: str, lat: float, lon: float) -> List[dict]:
    """Scrape Instamart with simple HTTP, fallback to browser"""
    # Instamart is part of the Swiggy platform
    search_url = f"https://www.swiggy.com/instamart/search?custom_back=true&query={quote(query)}"
    headers = {
        'User-Agent': USER_AGENTS[0],
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
        'Referer': 'https://www.swiggy.com/instamart/',
    }

    try:
        html = await fetch_page(search_url, headers)

        if not html or "cloudflare" in html.lower() or "access denied" in html.lower() or "blocked" in html.lower():
            print("Instamart blocked by Cloudflare, switching to browser automation")
            # Fallback to browser automation
            return scrape_instamart_browser(query, lat, lon)

        soup = BeautifulSoup(html, 'html.parser')
        products = []

        # Example parsing
        product_elements = soup.select('div[data-testid*="product"], div[class*="product"]')

        for element in product_elements[:10]:
            try:
                name_elem = element.select_one('h3, [class*="name"]')
                name = name_elem.get_text(strip=True) if name_elem else "Unknown Product"

                price_elem = element.select_one('[class*="price"]')
                price_text = price_elem.get_text(strip=True) if price_elem else ""

                if price_text:
                    price_match = re.search(r'[\d,]+(?:\.\d{2})?', price_text.replace(',', ''))
                    if price_match:
                        price = float(price_match.group())
                    else:
                        continue
                else:
                    continue

                products.append({
                    'name': name,
                    'price': price,
                    'brand': extract_brand(name),
                    'platform': 'instamart',
                    'available': True
                })
            except:
                continue

        return products

    except Exception as e:
        print(f"Instamart error: {e}")
        # If HTTP fails, try browser automation
        return scrape_instamart_browser(query, lat, lon)

async def scrape_all_platforms(query: str, latitude: float, longitude: float) -> Dict[str, List[dict]]:
    """Scrape all platforms in parallel with HTTP first, browser fallback"""

    tasks = [
        scrape_blinkit(query, latitude, longitude),
        scrape_zepto(query, latitude, longitude),
        scrape_bigbasket(query, latitude, longitude),
        scrape_instamart(query, latitude, longitude)
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    return {
        'blinkit': results[0] if not isinstance(results[0], Exception) else [],
        'zepto': results[1] if not isinstance(results[1], Exception) else [],
        'bigbasket': results[2] if not isinstance(results[2], Exception) else [],
        'instamart': results[3] if not isinstance(results[3], Exception) else []
    }

def extract_brand(name: str) -> str:
    """Extract brand from product name"""
    brands = ['Amul', 'Nandini', 'Mother Dairy', 'Heritage', 'Britannia', 'Haldiram', 'Bingo', 'Lay\'s', 'Parle', 'Britannia']
    for brand in brands:
        if brand.lower() in name.lower():
            return brand
    return name.split()[0] if name.split() else 'Unknown'