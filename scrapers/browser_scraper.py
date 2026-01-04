from camoufox.sync_api import Camoufox
import asyncio
from bs4 import BeautifulSoup
import re
from typing import List, Dict
from urllib.parse import quote

class BrowserScraper:
    def __init__(self):
        self.camoufox_instance = None
        self.browser = None
        self.context = None

    def init_browser(self):
        """Initialize Camoufox"""
        try:
            # Initialize Camoufox with options
            self.camoufox_instance = Camoufox(
                headless=True,
                humanize=True
            )
            # Enter the context manager to get browser
            self.browser = self.camoufox_instance.__enter__()
            # Create a new context
            self.context = self.browser.new_context()
        except Exception as e:
            print(f"Error initializing browser: {e}")
            raise

    def scrape_with_browser(self, url: str, lat: float, lon: float):
        """Scrape using Camoufox"""
        if not self.browser:
            self.init_browser()

        # Create a new page
        page = self.context.new_page()

        # Set geolocation
        try:
            page.context.set_geolocation({
                'latitude': lat,
                'longitude': lon,
                'accuracy': 100
            })
        except:
            # If geolocation fails, continue without it
            pass

        try:
            # Navigate to the URL
            page.goto(url, wait_until='networkidle')
            # Wait for additional time to ensure content loads
            page.wait_for_timeout(5000)

            # Extract HTML
            html = page.content()

        except Exception as e:
            print(f"Error scraping {url}: {e}")
            html = ""
        finally:
            # Close the page
            page.close()

        return html

    def close(self):
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.camoufox_instance:
            self.camoufox_instance.__exit__(None, None, None)

# Function to scrape Blinkit using browser
def scrape_blinkit_browser(query: str, lat: float, lon: float) -> List[dict]:
    """Scrape Blinkit using browser automation"""
    scraper = BrowserScraper()
    try:
        search_url = f"https://blinkit.com/s/?q={quote(query)}"
        html = scraper.scrape_with_browser(search_url, lat, lon)

        if not html:
            return []

        # Parse with BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')

        # Look for product containers (these would be the actual selectors)
        products = []

        # This is an example of how to parse - actual selectors would depend on Blinkit's HTML
        product_elements = soup.select('div[data-testid*="product"], div[class*="Product"], article')

        for element in product_elements[:10]:  # Limit to first 10 products
            try:
                # Extract name (example selectors - would need to be adjusted based on actual HTML)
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
        print(f"Browser scraping error for Blinkit: {e}")
        return []
    finally:
        scraper.close()

# Similar functions for other platforms
def scrape_zepto_browser(query: str, lat: float, lon: float) -> List[dict]:
    """Scrape Zepto using browser automation"""
    scraper = BrowserScraper()
    try:
        search_url = f"https://www.zepto.com/search?query={quote(query)}"
        html = scraper.scrape_with_browser(search_url, lat, lon)

        if not html:
            return []

        soup = BeautifulSoup(html, 'html.parser')
        products = []

        # Example parsing - adjust selectors based on actual HTML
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
        print(f"Browser scraping error for Zepto: {e}")
        return []
    finally:
        scraper.close()

def scrape_bigbasket_browser(query: str, lat: float, lon: float) -> List[dict]:
    """Scrape BigBasket using browser automation"""
    scraper = BrowserScraper()
    try:
        search_url = f"https://www.bigbasket.com/pc/?q={quote(query)}"
        html = scraper.scrape_with_browser(search_url, lat, lon)

        if not html:
            return []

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
        print(f"Browser scraping error for BigBasket: {e}")
        return []
    finally:
        scraper.close()

def scrape_instamart_browser(query: str, lat: float, lon: float) -> List[dict]:
    """Scrape Instamart using browser automation"""
    scraper = BrowserScraper()
    try:
        search_url = f"https://www.swiggy.com/instamart/search?custom_back=true&query={quote(query)}"
        html = scraper.scrape_with_browser(search_url, lat, lon)

        if not html:
            return []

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
        print(f"Browser scraping error for Instamart: {e}")
        return []
    finally:
        scraper.close()

def extract_brand(name: str) -> str:
    """Extract brand from product name"""
    brands = ['Amul', 'Nandini', 'Mother Dairy', 'Heritage', 'Britannia', 'Haldiram', 'Bingo', 'Lay\'s', 'Parle', 'Britannia']
    for brand in brands:
        if brand.lower() in name.lower():
            return brand
    return name.split()[0] if name.split() else 'Unknown'