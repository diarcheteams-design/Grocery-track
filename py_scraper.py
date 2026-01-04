#!/usr/bin/env python3
"""
Price Comparison Scraper - Python Implementation
Works with Undetected ChromeDriver to bypass anti-bot protection
"""

import json
import time
import random
import re
from datetime import datetime
from typing import List, Dict, Optional

try:
    import undetected_chromedriver as uc
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "undetected-chromedriver", "selenium"])
    import undetected_chromedriver as uc
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

# Color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class PriceComparisonScraper:
    def __init__(self, headless=True):
        """Initialize the scraper with undetected Chrome"""
        print(f"{Colors.OKCYAN}[INFO] Initializing scraper...{Colors.ENDC}")
        
        options = uc.ChromeOptions()
        
        if headless:
            options.add_argument('--headless=new')
        
        # Anti-detection settings
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        
        # Random user agent
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        options.add_argument(f'user-agent={random.choice(user_agents)}')
        
        try:
            self.driver = uc.Chrome(options=options, use_subprocess=False, version_main=None)
            
            # Remove webdriver flag
            try:
                self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            except Exception:
                # Some versions may not allow execute_script immediately; ignore
                pass
            
            print(f"{Colors.OKGREEN}[SUCCESS] Browser initialized{Colors.ENDC}")
        except Exception as e:
            print(f"{Colors.FAIL}[ERROR] Failed to initialize browser: {e}{Colors.ENDC}")
            raise
    
    def extract_brand(self, product_name: str) -> str:
        """Extract brand name from product name"""
        common_brands = [
            'Amul', 'Nandini', 'Mother Dairy', 'Heritage', 'Arokya',
            'Britannia', 'Parle', 'Nestle', 'Cadbury', 'ITC',
            'Tata', 'Haldiram', 'MTR', 'Dabur', 'Patanjali',
            'Kwality', 'Govardhan', 'Milky Mist', 'Aavin', 'Everyday',
            'Good Life', 'Aashirvaad', 'Fortune', 'Sundrop'
        ]
        
        name_upper = product_name.upper()
        for brand in common_brands:
            if brand.upper() in name_upper:
                return brand
        
        # Fallback: return first word
        return product_name.split()[0] if product_name else "Unknown"
    
    def extract_price(self, price_text: str) -> float:
        """Extract numeric price from text"""
        if not price_text:
            return 0.0
        
        # Remove currency symbols and extract number
        price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
        if price_match:
            try:
                return float(price_match.group())
            except Exception:
                return 0.0
        return 0.0
    
    def human_delay(self, min_sec=1, max_sec=3):
        """Add random human-like delay"""
        time.sleep(random.uniform(min_sec, max_sec))
    
    def scroll_page(self):
        """Simulate human scrolling"""
        try:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/3);")
            self.human_delay(0.5, 1)
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
            self.human_delay(0.5, 1)
        except Exception:
            pass
    
    def scrape_blinkit(self, query: str) -> List[Dict]:
        """Scrape Blinkit for products"""
        print(f"{Colors.WARNING}[Blinkit]{Colors.ENDC} ⏳ Fetching...")
        products = []
        
        try:
            # Use Blinkit's query param format
            url = f'https://blinkit.com/s/?q={query.replace(" ", "%20")}'
            print(f"{Colors.OKCYAN}[INFO] Navigating to {url}{Colors.ENDC}")
            
            self.driver.get(url)
            self.human_delay(3, 5)
            
            # Wait for products to load with multiple selector attempts
            selectors = [
                '[class*="Product"]',
                'div[class*="product"]',
                '[data-testid*="product"]'
            ]
            
            products_found = False
            for selector in selectors:
                try:
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    products_found = True
                    break
                except TimeoutException:
                    continue
            
            if not products_found:
                print(f"{Colors.WARNING}[WARN] Products didn't load on Blinkit{Colors.ENDC}")
                return []
            
            self.scroll_page()
            
            # Extract products
            elements = self.driver.find_elements(By.CSS_SELECTOR, selectors[0])[:15]
            print(f"{Colors.OKCYAN}[INFO] Found {len(elements)} product elements{Colors.ENDC}")
            
            for elem in elements:
                try:
                    # Try multiple selector combinations
                    name = None
                    price_text = None
                    image = None
                    
                    # Name selectors
                    for name_sel in ['[class*="name"]', '[class*="title"]', 'h3', 'h4']:
                        try:
                            name = elem.find_element(By.CSS_SELECTOR, name_sel).text.strip()
                            if name:
                                break
                        except Exception:
                            continue
                    
                    # Price selectors
                    for price_sel in ['[class*="price"]', '[class*="Price"]', 'span[class*="amount"]']:
                        try:
                            price_text = elem.find_element(By.CSS_SELECTOR, price_sel).text.strip()
                            if price_text:
                                break
                        except Exception:
                            continue
                    
                    # Image
                    try:
                        image = elem.find_element(By.TAG_NAME, 'img').get_attribute('src')
                    except Exception:
                        image = ''
                    
                    if name and price_text:
                        price = self.extract_price(price_text)
                        if price > 0:
                            products.append({
                                'name': name,
                                'price': price,
                                'image': image,
                                'available': True,
                                'brand': self.extract_brand(name),
                                'platform': 'blinkit'
                            })
                
                except Exception:
                    continue
            
            print(f"{Colors.WARNING}[Blinkit]{Colors.ENDC} ✓ Found {len(products)} products")
            return products
            
        except Exception as e:
            print(f"{Colors.FAIL}[Blinkit] ERROR: {str(e)}{Colors.ENDC}")
            return []
    
    def scrape_zepto(self, query: str) -> List[Dict]:
        """Scrape Zepto for products"""
        print(f"{Colors.OKBLUE}[Zepto]{Colors.ENDC} ⏳ Fetching...")
        products = []
        
        try:
            url = f'https://www.zepto.com/search?query={query.replace(" ", "%20")}'
            print(f"{Colors.OKCYAN}[INFO] Navigating to {url}{Colors.ENDC}")
            
            self.driver.get(url)
            self.human_delay(3, 5)
            
            # Wait for products
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid*="product"], div[class*="product"]'))
                )
            except TimeoutException:
                print(f"{Colors.WARNING}[WARN] Products didn't load on Zepto{Colors.ENDC}")
                return []
            
            self.scroll_page()
            
            # Extract products
            elements = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="product"], [data-testid*="product"]')[:15]
            print(f"{Colors.OKCYAN}[INFO] Found {len(elements)} product elements{Colors.ENDC}")
            
            for elem in elements:
                try:
                    name = None
                    price_text = None
                    
                    # Try different selectors
                    for sel in ['h4', 'h3', '[class*="name"]', '[class*="title"]']:
                        try:
                            name = elem.find_element(By.CSS_SELECTOR, sel).text.strip()
                            if name:
                                break
                        except Exception:
                            continue
                    
                    for sel in ['[class*="price"]', 'span[class*="amount"]']:
                        try:
                            price_text = elem.find_element(By.CSS_SELECTOR, sel).text.strip()
                            if price_text:
                                break
                        except Exception:
                            continue
                    
                    try:
                        image = elem.find_element(By.TAG_NAME, 'img').get_attribute('src')
                    except Exception:
                        image = ''
                    
                    if name and price_text:
                        price = self.extract_price(price_text)
                        if price > 0:
                            products.append({
                                'name': name,
                                'price': price,
                                'image': image,
                                'available': True,
                                'brand': self.extract_brand(name),
                                'platform': 'zepto'
                            })
                
                except Exception:
                    continue
            
            print(f"{Colors.OKBLUE}[Zepto]{Colors.ENDC} ✓ Found {len(products)} products")
            return products
            
        except Exception as e:
            print(f"{Colors.FAIL}[Zepto] ERROR: {str(e)}{Colors.ENDC}")
            return []
    
    def scrape_bigbasket(self, query: str) -> List[Dict]:
        """Scrape BigBasket for products"""
        print(f"{Colors.OKGREEN}[BigBasket]{Colors.ENDC} ⏳ Fetching...")
        products = []
        
        try:
            url = f'https://www.bigbasket.com/ps/?q={query.replace(" ", "%20")}'
            print(f"{Colors.OKCYAN}[INFO] Navigating to {url}{Colors.ENDC}")
            
            self.driver.get(url)
            self.human_delay(3, 5)
            
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, 'div[class*="product"], li[class*="product"]'))
                )
            except TimeoutException:
                print(f"{Colors.WARNING}[WARN] Products didn't load on BigBasket{Colors.ENDC}")
                return []
            
            self.scroll_page()
            
            elements = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="product"], li[class*="product"]')[:15]
            print(f"{Colors.OKCYAN}[INFO] Found {len(elements)} product elements{Colors.ENDC}")
            
            for elem in elements:
                try:
                    name = None
                    price_text = None
                    
                    for sel in ['h3', 'a[class*="title"]', '[class*="name"]']:
                        try:
                            name = elem.find_element(By.CSS_SELECTOR, sel).text.strip()
                            if name:
                                break
                        except Exception:
                            continue
                    
                    for sel in ['span[class*="discnt"]', 'span[class*="price"]', '[class*="Price"]']:
                        try:
                            price_text = elem.find_element(By.CSS_SELECTOR, sel).text.strip()
                            if price_text:
                                break
                        except Exception:
                            continue
                    
                    try:
                        image = elem.find_element(By.TAG_NAME, 'img').get_attribute('src')
                    except Exception:
                        image = ''
                    
                    if name and price_text:
                        price = self.extract_price(price_text)
                        if price > 0:
                            products.append({
                                'name': name,
                                'price': price,
                                'image': image,
                                'available': True,
                                'brand': self.extract_brand(name),
                                'platform': 'bigbasket'
                            })
                
                except Exception:
                    continue
            
            print(f"{Colors.OKGREEN}[BigBasket]{Colors.ENDC} ✓ Found {len(products)} products")
            return products
            
        except Exception as e:
            print(f"{Colors.FAIL}[BigBasket] ERROR: {str(e)}{Colors.ENDC}")
            return []
    
    def scrape_instamart(self, query: str) -> List[Dict]:
        """Scrape Instamart for products"""
        print(f"{Colors.FAIL}[Instamart]{Colors.ENDC} ⏳ Fetching...")
        products = []
        
        try:
            url = f'https://www.swiggy.com/instamart/search?custom_back=true&query={query.replace(" ", "%20")}'
            print(f"{Colors.OKCYAN}[INFO] Navigating to {url}{Colors.ENDC}")
            
            self.driver.get(url)
            self.human_delay(3, 5)
            
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, 'div[class*="item"], div[class*="product"]'))
                )
            except TimeoutException:
                print(f"{Colors.WARNING}[WARN] Products didn't load on Instamart{Colors.ENDC}")
                return []
            
            self.scroll_page()
            
            elements = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="item"], div[class*="product"]')[:15]
            print(f"{Colors.OKCYAN}[INFO] Found {len(elements)} product elements{Colors.ENDC}")
            
            for elem in elements:
                try:
                    name = None
                    price_text = None
                    
                    for sel in ['[class*="itemName"]', '[class*="name"]', 'div[class*="title"]']:
                        try:
                            name = elem.find_element(By.CSS_SELECTOR, sel).text.strip()
                            if name:
                                break
                        except Exception:
                            continue
                    
                    for sel in ['[class*="itemPrice"]', '[class*="price"]', 'span[class*="amount"]']:
                        try:
                            price_text = elem.find_element(By.CSS_SELECTOR, sel).text.strip()
                            if price_text:
                                break
                        except Exception:
                            continue
                    
                    try:
                        image = elem.find_element(By.TAG_NAME, 'img').get_attribute('src')
                    except Exception:
                        image = ''
                    
                    if name and price_text:
                        price = self.extract_price(price_text)
                        if price > 0:
                            products.append({
                                'name': name,
                                'price': price,
                                'image': image,
                                'available': True,
                                'brand': self.extract_brand(name),
                                'platform': 'instamart'
                            })
                
                except Exception:
                    continue
            
            print(f"{Colors.FAIL}[Instamart]{Colors.ENDC} ✓ Found {len(products)} products")
            return products
            
        except Exception as e:
            print(f"{Colors.FAIL}[Instamart] ERROR: {str(e)}{Colors.ENDC}")
            return []
    
    def search_all_platforms(self, query: str) -> Dict:
        """Search all platforms and return grouped results"""
        print(f"\n{Colors.HEADER}{'='*80}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.OKCYAN}Searching for: \"{query}\"{Colors.ENDC}")
        print(f"{Colors.HEADER}{'='*80}{Colors.ENDC}\n")
        
        start_time = time.time()
        
        # Scrape all platforms
        blinkit = self.scrape_blinkit(query)
        zepto = self.scrape_zepto(query)
        bigbasket = self.scrape_bigbasket(query)
        instamart = self.scrape_instamart(query)
        
        # Group by brand
        brand_map = {}
        all_products = {
            'blinkit': blinkit,
            'zepto': zepto,
            'bigbasket': bigbasket,
            'instamart': instamart
        }
        
        for platform, products in all_products.items():
            for product in products:
                brand = product['brand']
                
                if brand not in brand_map:
                    brand_map[brand] = {
                        'brand': brand,
                        'name': product['name'],
                        'image': product['image'],
                        'prices': []
                    }
                
                brand_map[brand]['prices'].append({
                    'platform': platform,
                    'price': product['price'],
                    'available': product['available']
                })
        
        # Calculate best prices
        grouped_products = []
        for brand_data in brand_map.values():
            available_prices = [p['price'] for p in brand_data['prices'] if p['available'] and p['price'] > 0]
            
            if available_prices:
                best_price = min(available_prices)
                best_platform = next(p for p in brand_data['prices'] if p['price'] == best_price)
                
                grouped_products.append({
                    **brand_data,
                    'bestPrice': best_price,
                    'bestPlatform': best_platform
                })
        
        # Sort by price
        grouped_products.sort(key=lambda x: x['bestPrice'])
        
        elapsed = time.time() - start_time
        
        # Display results
        self.display_results(grouped_products, elapsed)
        
        # Save to JSON
        self.save_results(query, grouped_products)
        
        return {
            'query': query,
            'timestamp': datetime.now().isoformat(),
            'results': grouped_products
        }
    
    def display_results(self, products: List[Dict], elapsed: float):
        """Display results in terminal"""
        print(f"\n{Colors.OKCYAN}Completed in {elapsed:.2f}s{Colors.ENDC}")
        print(f"\n{Colors.HEADER}{'='*80}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.OKCYAN}PRICE COMPARISON RESULTS{Colors.ENDC}")
        print(f"{Colors.HEADER}{'='*80}{Colors.ENDC}\n")
        
        if not products:
            print(f"{Colors.FAIL}No products found. Try a different search term.{Colors.ENDC}\n")
            return
        
        for idx, product in enumerate(products, 1):
            print(f"{Colors.BOLD}{idx}. {product['brand']}{Colors.ENDC}")
            print(f"   {product['name'][:70]}...")
            print(f"   {Colors.OKGREEN}Best Price: ₹{product['bestPrice']}{Colors.ENDC}")
            print(f"   Available on: {product['bestPlatform']['platform'].title()}\n")
            
            print("   Price Breakdown:")
            sorted_prices = sorted(product['prices'], key=lambda x: x['price'])
            
            for price_data in sorted_prices:
                status = '✓' if price_data['available'] else '✗'
                color = Colors.OKGREEN if price_data['price'] == product['bestPrice'] else Colors.ENDC
                print(f"      {status} {price_data['platform'].title().ljust(12)} {color}₹{price_data['price']}{Colors.ENDC}")
            
            print()
        
        print(f"{Colors.HEADER}{'='*80}{Colors.ENDC}\n")
    
    def save_results(self, query: str, products: List[Dict]):
        """Save results to JSON file"""
        output = {
            'query': query,
            'timestamp': datetime.now().isoformat(),
            'totalBrands': len(products),
            'results': products
        }
        
        filename = f'results_{query.replace(" ", "_")}_{int(time.time())}.json'
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        print(f"{Colors.WARNING}Results saved to {filename}{Colors.ENDC}\n")
    
    def close(self):
        """Close the browser"""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            print(f"{Colors.OKCYAN}[INFO] Browser closed{Colors.ENDC}")


def main():
    """Main CLI interface"""
    print(f"{Colors.BOLD}{Colors.OKCYAN}")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║    PRICE COMPARISON SCRAPER - PYTHON VERSION               ║")
    print("║    Using Undetected ChromeDriver                           ║")
    print("╚════════════════════════════════════════════════════════════╝")
    print(f"{Colors.ENDC}\n")
    
    scraper = None
    
    try:
        scraper = PriceComparisonScraper(headless=True)
        
        while True:
            query = input(f"\n{Colors.OKCYAN}Enter product name (or 'exit' to quit): {Colors.ENDC}").strip()
            
            if query.lower() == 'exit':
                print(f"\n{Colors.WARNING}Thank you for using Price Comparison Scraper!{Colors.ENDC}\n")
                break
            
            if not query:
                print(f"{Colors.FAIL}Please enter a product name.{Colors.ENDC}")
                continue
            
            scraper.search_all_platforms(query)
    
    except KeyboardInterrupt:
        print(f"\n\n{Colors.WARNING}Interrupted by user{Colors.ENDC}")
    
    except Exception as e:
        print(f"\n{Colors.FAIL}Fatal error: {e}{Colors.ENDC}")
    
    finally:
        if scraper:
            scraper.close()


if __name__ == '__main__':
    main()
