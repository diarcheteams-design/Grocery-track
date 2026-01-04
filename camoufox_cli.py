#!/usr/bin/env python3
"""
Price Comparison Scraper using Camoufox
Anti-detect browser that bypasses Cloudflare protection
"""

import json
import time
import random
import re
import os
from datetime import datetime
from typing import List, Dict, Optional
from collections import defaultdict

try:
    from camoufox.sync_api import Camoufox
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.prompt import Prompt
except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", 
                          "camoufox[geoip]", "playwright", "rich"])
    subprocess.check_call([sys.executable, "-m", "playwright", "install", "firefox"])
    from camoufox.sync_api import Camoufox
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.prompt import Prompt

console = Console()

# ============================================================================
# UTILITIES
# ============================================================================

class BrandExtractor:
    """Extract brand names from product names"""
    
    BRANDS = [
        'Amul', 'Nandini', 'Mother Dairy', 'Heritage', 'Arokya',
        'Britannia', 'Parle', 'Nestle', 'Cadbury', 'ITC',
        'Tata', 'Haldiram', 'MTR', 'Dabur', 'Patanjali',
        'Kwality', 'Govardhan', 'Milky Mist', 'Aavin', 'Everyday',
        'Aashirvaad', 'Fortune', 'Sundrop', 'Saffola', 'Catch',
        'MDH', 'Everest', 'Good Life', 'Madhur'
    ]
    
    @classmethod
    def extract(cls, product_name: str) -> str:
        if not product_name:
            return "Unknown"
        
        name_upper = product_name.upper()
        
        for brand in cls.BRANDS:
            if brand.upper() in name_upper:
                return brand
        
        # Fallback: first word
        return product_name.split()[0]


class PriceParser:
    """Parse prices from text"""
    
    @staticmethod
    def parse(price_text: str) -> float:
        if not price_text:
            return 0.0
        
        # Remove commas and extract numbers
        numbers = re.findall(r'[\d,]+\.?\d*', price_text.replace(',', ''))
        
        if numbers:
            # Take the first (usually offer price)
            return float(numbers[0])
        
        return 0.0


class HumanBehavior:
    """Simulate human-like browser behavior"""
    
    @staticmethod
    def delay(min_sec=1, max_sec=3):
        time.sleep(random.uniform(min_sec, max_sec))
    
    @staticmethod
    def scroll(page, target_percentage=0.5):
        """Scroll page naturally"""
        try:
            total_height = page.evaluate('document.body.scrollHeight')
            target = int(total_height * target_percentage)
            
            current = 0
            while current < target:
                step = random.randint(200, 400)
                current += step
                page.evaluate(f'window.scrollTo(0, {min(current, target)})')
                time.sleep(random.uniform(0.2, 0.4))
        except:
            pass
    
    @staticmethod
    def random_mouse_move(page):
        """Move mouse randomly"""
        try:
            x = random.randint(100, 800)
            y = random.randint(100, 600)
            page.mouse.move(x, y)
            time.sleep(random.uniform(0.1, 0.3))
        except:
            pass



class OCRHelper:
    """Helper class for OCR fallback"""
    
    _model = None
    
    @classmethod
    def get_model(cls):
        """Lazy load OCR model"""
        if cls._model is None:
            try:
                from doctr.models import ocr_predictor
                import logging
                # Suppress doctr logging
                logging.getLogger("doctr").setLevel(logging.ERROR)
                cls._model = ocr_predictor(pretrained=True)
            except ImportError:
                console.print("[red]OCR dependencies missing. Install: pip install python-doctr[tf/torch][/red]")
                return None
            except Exception as e:
                console.print(f"[red]OCR init error: {e}[/red]")
                return None
        return cls._model

    @staticmethod
    def extract_price_from_element(element) -> float:
        """Take screenshot of element and extract price via OCR"""
        try:
            # 1. Take screenshot of the element
            png_bytes = element.screenshot()
            
            # 2. Get model
            model = OCRHelper.get_model()
            if not model:
                return 0.0
                
            # 3. Process image
            # Doctr expects a list of images or a file path. 
            # We can write to temp or try to pass bytes if supported, but DocumentFile.from_images usually takes numpy arrays.
            # Let's convert bytes to numpy array via PIL which we can rely on if we have doctr.
            import io
            from PIL import Image
            import numpy as np
            
            image = Image.open(io.BytesIO(png_bytes))
            # Convert to numpy (RGB)
            if image.mode != 'RGB':
                image = image.convert('RGB')
            img_array = np.array(image)
            
            # 4. Predict
            result = model([img_array])
            
            # 5. Extract text and find price
            extracted_text = result.render()
            
            # Simple heuristic: find numbers
            # We can reuse the PriceParser logic on the whole text
            # But the whole text might contain "Product Name 500g Rs 200", so we need to be careful.
            # Often price is clearly "₹200" or "Rs 200" or just "200".
            
            # Let's try to find text lines that look like prices
            import re
            lines = extracted_text.split('\n')
            best_price = 0.0
            
            for line in lines:
                # Look for currency symbols or clean numbers
                # Prioritize lines with '₹' or 'Rs'
                if '₹' in line or 'rs' in line.lower() or 'mrp' in line.lower():
                    p = PriceParser.parse(line)
                    if p > 0:
                        # If we find explicit price-like line, prefer it
                        return p
                
                # Fallback: just parse any number, keep max? No, usually price is not the max number (grams etc)
                # But in a product card, the price is usually the most prominent number (but font size isn't in simple render)
                
            # Second pass: just parse everything and hope for the best if no currency symbol found
            # Maybe the largest number? Or the one that looks like a reasonable price?
            # For now, let's take the first valid price found as a fallback if no currency symbol
            if best_price == 0:
                for line in lines:
                    p = PriceParser.parse(line)
                    if p > 0:
                        best_price = p
                        break
                        
            return best_price
            
        except Exception as e:
            # console.print(f"[dim]OCR failed: {e}[/dim]")
            return 0.0


# ============================================================================
# PLATFORM SCRAPERS
# ============================================================================

class PlatformScraper:
    """Base class for platform scrapers"""
    
    SELECTORS = {}
    
    def __init__(self, page):
        self.page = page

    def _try_handle_permissions_and_banners(self, url: str):
        """Try granting geolocation, clicking common allow/accept banners and cookie buttons.

        This helps pages that block content until location/cookies are accepted.
        """
    
            # Grant geolocation permission for the origin (best-effort)
        try:
                origin = url.split("/", 3)[:3]
                origin = "/".join(origin)
                if hasattr(self.page, 'context') and self.page.context:
                    try:
                        self.page.context.grant_permissions(['geolocation'], origin=origin)
                    except Exception:
                        # Some Camoufox/Playwright wrappers may not support origin arg
                        try:
                            self.page.context.grant_permissions(['geolocation'])
                        except Exception:
                            pass
                    # Try to set a reasonable fallback geolocation (Delhi coords)
                    try:
                        self.page.context.set_geolocation({'latitude': 28.6139, 'longitude': 77.2090})
                    except Exception:
                        pass
        except Exception:
            pass

        # Try to click common buttons that block content: Accept cookies, Allow location, Close banners
        try:
            # common button texts to attempt
            btn_texts = [
                'Allow location', 'Allow', 'Use my location', 'Share location',
                'Accept', 'I agree', 'Got it', 'Close', 'No thanks'
            ]

            for text in btn_texts:
                try:
                    # Playwright has text selector support
                    sel = f"button:has-text(\"{text}\")"
                    btn = self.page.query_selector(sel)
                    if btn:
                        try:
                            btn.click()
                            time.sleep(0.6)
                        except Exception:
                            pass
                except Exception:
                    continue
        except Exception:
            pass

    def _save_debug_snapshot(self, platform: str, debug_dir: str = 'output/debug'):
        try:
            ts = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
            base = os.path.join(debug_dir, f"{platform}-{ts}")
            os.makedirs(base, exist_ok=True)
            png = os.path.join(base, 'page.png')
            html = os.path.join(base, 'page.html')
            try:
                self.page.screenshot(path=png, full_page=True)
            except Exception:
                pass
            try:
                with open(html, 'w', encoding='utf-8') as f:
                    f.write(self.page.content())
            except Exception:
                pass
        except Exception:
            pass
    
    def find_with_fallback(self, element, selectors):
        """Try selectors until one works"""
        for selector in selectors:
            try:
                result = element.query_selector(selector)
                if result:
                    return result
            except:
                continue
        return None
    
    def find_all_with_fallback(self, selectors):
        """Try selectors until one returns results"""
        for selector in selectors:
            try:
                results = self.page.query_selector_all(selector)
                if results:
                    return results
            except:
                continue
        return []


class BlinkitScraper(PlatformScraper):
    """Scraper for Blinkit"""
    
    SELECTORS = {
        'product': [
            'div[class*="Product"]',
            'div[data-testid*="product"]',
            'article'
        ],
        'name': [
            'div[class*="Product__UpdatedTitle"]',
            '[class*="product-name"]',
            '[class*="ProductName"]',
            'h3',
            'h4'
        ],
        'price': [
            'div[class*="Product__UpdatedPriceAndAtcContainer"]',
            'span[class*="price"]',
            'div[class*="Price"]',
            '[class*="product-price"]'
        ],
        'image': ['img']
    }
    
    def scrape(self, query: str) -> List[Dict]:
        console.print(f"[yellow][Blinkit][/yellow] ⏳ Fetching...")
        
        try:
            url = f'https://blinkit.com/s/{query.replace(" ", "%20")}'
            self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            HumanBehavior.delay(3, 5)
            HumanBehavior.random_mouse_move(self.page)
            
            # Wait for products
            for selector in self.SELECTORS['product']:
                try:
                    self.page.wait_for_selector(selector, timeout=10000)
                    break
                except PlaywrightTimeout:
                    continue
            
            HumanBehavior.scroll(self.page, 0.4)
            HumanBehavior.delay(1, 2)
            
            # Extract products
            elements = self.find_all_with_fallback(self.SELECTORS['product'])[:12]
            
            if not elements:
                console.print(f"[yellow][Blinkit][/yellow] ⚠️  No products found")
                return []
            
            products = []
            for elem in elements:
                try:
                    name_elem = self.find_with_fallback(elem, self.SELECTORS['name'])
                    price_elem = self.find_with_fallback(elem, self.SELECTORS['price'])
                    
                    if name_elem and price_elem:
                        name = name_elem.text_content().strip()
                        price_text = price_elem.text_content().strip()
                        price = PriceParser.parse(price_text)
                        
                        if name and price > 0:
                            img_elem = self.find_with_fallback(elem, self.SELECTORS['image'])
                            image = img_elem.get_attribute('src') if img_elem else ''
                            
                            products.append({
                                'name': name,
                                'price': price,
                                'image': image,
                                'available': True,
                                'brand': BrandExtractor.extract(name),
                                'platform': 'blinkit',
                                'url': url
                            })
                except:
                    continue
            
            console.print(f"[yellow][Blinkit][/yellow] ✓ Found {len(products)} products")
            return products
            
        except Exception as e:
            console.print(f"[yellow][Blinkit][/yellow] ✗ Error: {str(e)[:50]}")
            return []


class ZeptoScraper(PlatformScraper):
    """Scraper for Zepto"""
    
    SELECTORS = {
        'product': [
            'div[class*="product"]',
            '[data-testid*="product"]',
            'article'
        ],
        'name': ['h4', 'h3', '[class*="name"]', '[class*="title"]'],
        'price': ['[class*="price"]', 'span[class*="amount"]'],
        'image': ['img']
    }
    
    def scrape(self, query: str) -> List[Dict]:
        console.print(f"[blue][Zepto][/blue] ⏳ Fetching...")
        
        try:
            url = f'https://www.zepto.com/search?query={query.replace(" ", "%20")}'
            self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            HumanBehavior.delay(3, 5)
            HumanBehavior.random_mouse_move(self.page)
            
            for selector in self.SELECTORS['product']:
                try:
                    self.page.wait_for_selector(selector, timeout=10000)
                    break
                except PlaywrightTimeout:
                    continue
            
            HumanBehavior.scroll(self.page, 0.4)
            HumanBehavior.delay(1, 2)
            
            elements = self.find_all_with_fallback(self.SELECTORS['product'])[:12]
            
            if not elements:
                console.print(f"[blue][Zepto][/blue] ⚠️  No products found")
                return []
            
            products = []
            for elem in elements:
                try:
                    name_elem = self.find_with_fallback(elem, self.SELECTORS['name'])
                    price_elem = self.find_with_fallback(elem, self.SELECTORS['price'])
                    
                    if name_elem and price_elem:
                        name = name_elem.text_content().strip()
                        price_text = price_elem.text_content().strip()
                        price = PriceParser.parse(price_text)
                        
                        if name and price > 0:
                            img_elem = self.find_with_fallback(elem, self.SELECTORS['image'])
                            image = img_elem.get_attribute('src') if img_elem else ''
                            
                            products.append({
                                'name': name,
                                'price': price,
                                'image': image,
                                'available': True,
                                'brand': BrandExtractor.extract(name),
                                'platform': 'zepto',
                                'url': url
                            })
                except:
                    continue
            
            console.print(f"[blue][Zepto][/blue] ✓ Found {len(products)} products")
            return products
            
        except Exception as e:
            console.print(f"[blue][Zepto][/blue] ✗ Error: {str(e)[:50]}")
            return []


class BigBasketScraper(PlatformScraper):
    """Scraper for BigBasket"""
    
    SELECTORS = {
        'product': [
            'div[class*="product"]',
            'li[class*="product"]',
            'article'
        ],
        'name': ['h3', 'a[class*="title"]', '[class*="name"]'],
        'price': ['span[class*="discnt"]', 'span[class*="price"]'],
        'image': ['img']
    }

    def scrape(self, query: str) -> List[Dict]:
        console.print(f"[green][BigBasket][/green] ⏳ Fetching...")
        
        try:
            url = f'https://www.bigbasket.com/ps/?q={query.replace(" ", "%20")}'
            self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            HumanBehavior.delay(3, 5)
            HumanBehavior.random_mouse_move(self.page)
            
            for selector in self.SELECTORS['product']:
                try:
                    self.page.wait_for_selector(selector, timeout=10000)
                    break
                except PlaywrightTimeout:
                    continue
            
            HumanBehavior.scroll(self.page, 0.4)
            HumanBehavior.delay(1, 2)
            
            elements = self.find_all_with_fallback(self.SELECTORS['product'])[:12]
            
            if not elements:
                console.print(f"[green][BigBasket][/green] ⚠️  No products found")
                return []
            
            products = []
            for elem in elements:
                try:
                    name_elem = self.find_with_fallback(elem, self.SELECTORS['name'])
                    price_elem = self.find_with_fallback(elem, self.SELECTORS['price'])
                    
                    name = ""
                    price = 0.0

                    # 1. Try DOM extraction
                    if name_elem:
                        name = name_elem.text_content().strip()
                    
                    if price_elem:
                        price_text = price_elem.text_content().strip()
                        price = PriceParser.parse(price_text)

                    # 2. Fallback to OCR if price is missing but name exists
                    if name and (price <= 0):
                        # Use OCR on the product element
                        console.print(f"[green][BigBasket][/green] 📸 OCR scanning for: {name[:20]}...")
                        price = OCRHelper.extract_price_from_element(elem)

                    if name and price > 0:
                        img_elem = self.find_with_fallback(elem, self.SELECTORS['image'])
                        image = img_elem.get_attribute('src') if img_elem else ''
                        
                        products.append({
                            'name': name,
                            'price': price,
                            'image': image,
                            'available': True,
                            'brand': BrandExtractor.extract(name),
                            'platform': 'bigbasket',
                            'url': url
                        })
                except:
                    continue
            
            console.print(f"[green][BigBasket][/green] ✓ Found {len(products)} products")
            return products
            
        except Exception as e:
            console.print(f"[green][BigBasket][/green] ✗ Error: {str(e)[:50]}")
            return []


class InstamartScraper(PlatformScraper):
    """Scraper for Swiggy Instamart"""
    
    SELECTORS = {
        'product': [
            'div[class*="item"]',
            'div[class*="product"]',
            'article'
        ],
        'name': ['[class*="itemName"]', '[class*="name"]', 'h3', 'h4'],
        'price': ['[class*="itemPrice"]', '[class*="price"]'],
        'image': ['img']
    }

    def scrape(self, query: str) -> List[Dict]:
        console.print(f"[red][Instamart][/red] ⏳ Fetching...")
        
        try:
            url = f'https://www.swiggy.com/instamart/search?custom_back=true&query={query.replace(" ", "%20")}'
            self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            HumanBehavior.delay(3, 5)
            HumanBehavior.random_mouse_move(self.page)
            
            for selector in self.SELECTORS['product']:
                try:
                    self.page.wait_for_selector(selector, timeout=10000)
                    break
                except PlaywrightTimeout:
                    continue
            
            HumanBehavior.scroll(self.page, 0.4)
            HumanBehavior.delay(1, 2)
            
            elements = self.find_all_with_fallback(self.SELECTORS['product'])[:12]
            
            if not elements:
                console.print(f"[red][Instamart][/red] ⚠️  No products found")
                return []
            
            products = []
            for elem in elements:
                try:
                    name_elem = self.find_with_fallback(elem, self.SELECTORS['name'])
                    price_elem = self.find_with_fallback(elem, self.SELECTORS['price'])
                    
                    name = ""
                    price = 0.0

                    # 1. Try DOM extraction
                    if name_elem:
                        name = name_elem.text_content().strip()
                    
                    if price_elem:
                        price_text = price_elem.text_content().strip()
                        price = PriceParser.parse(price_text)

                    # 2. Fallback to OCR if price is missing but name exists
                    if name and (price <= 0):
                        # Use OCR on the product element
                        console.print(f"[red][Instamart][/red] 📸 OCR scanning for: {name[:20]}...")
                        price = OCRHelper.extract_price_from_element(elem)

                    if name and price > 0:
                        img_elem = self.find_with_fallback(elem, self.SELECTORS['image'])
                        image = img_elem.get_attribute('src') if img_elem else ''
                        
                        products.append({
                            'name': name,
                            'price': price,
                            'image': image,
                            'available': True,
                            'brand': BrandExtractor.extract(name),
                            'platform': 'instamart',
                            'url': url
                        })
                except:
                    continue
            
            console.print(f"[red][Instamart][/red] ✓ Found {len(products)} products")
            return products
            
        except Exception as e:
            console.print(f"[red][Instamart][/red] ✗ Error: {str(e)[:50]}")
            return []


# ============================================================================
# MAIN SCRAPER
# ============================================================================

class PriceComparisonScraper:
    """Main scraper coordinating all platforms"""
    
    def __init__(self, headless=True):
        console.print("[cyan][INFO][/cyan] Initializing Camoufox browser...")
        # We defer creating the Camoufox browser until we actually run a search
        # because Camoufox is best used via its context manager (with Camoufox(...)).
        self.headless = headless
        console.print("[green][SUCCESS][/green] Ready\n")
    
    def search_all_platforms(self, query: str) -> Dict:
        """Search all platforms and return grouped results"""
        console.print(Panel.fit(
            f"[bold cyan]Searching for: \"{query}\"[/bold cyan]",
            border_style="cyan"
        ))

        start_time = time.time()

        # Create a Camoufox browser context for this search (ensures proper cleanup)
        results_bundle = {}
        try:
            with Camoufox(headless=self.headless, humanize=True, geoip=True, locale='en-IN') as browser:
                page = browser.new_page(viewport={'width': 1920, 'height': 1080})

                # Scrape all platforms using the same page instance
                blinkit = BlinkitScraper(page).scrape(query)
                zepto = ZeptoScraper(page).scrape(query)
                bigbasket = BigBasketScraper(page).scrape(query)
                instamart = InstamartScraper(page).scrape(query)

                results_bundle = {
                    'blinkit': blinkit,
                    'zepto': zepto,
                    'bigbasket': bigbasket,
                    'instamart': instamart
                }

        except Exception as e:
            console.print(f"[red]Error while running Camoufox: {e}[/red]")
            results_bundle = {'blinkit': [], 'zepto': [], 'bigbasket': [], 'instamart': []}

        elapsed = time.time() - start_time
        
        # Group by brand
        grouped = self.group_by_brand(results_bundle)
        
        # Display results
        self.display_results(grouped, query, elapsed)
        
        # Save to JSON
        self.save_results(query, grouped)
        
        return grouped
    
    def group_by_brand(self, all_products: Dict[str, List[Dict]]) -> List[Dict]:
        """Group products by brand and find best prices"""
        
        brand_map = defaultdict(lambda: {
            'brand': '',
            'name': '',
            'image': '',
            'prices': []
        })
        
        for platform, products in all_products.items():
            for product in products:
                brand = product['brand']
                
                if not brand_map[brand]['name']:
                    brand_map[brand].update({
                        'brand': brand,
                        'name': product['name'],
                        'image': product['image']
                    })
                
                brand_map[brand]['prices'].append({
                    'platform': platform,
                    'price': product['price'],
                    'available': product['available'],
                    'url': product.get('url', '')
                })
        
        # Calculate best prices
        result = []
        for brand_data in brand_map.values():
            available_prices = [
                p for p in brand_data['prices'] 
                if p['available'] and p['price'] > 0
            ]
            
            if available_prices:
                best_price = min(p['price'] for p in available_prices)
                best_platform = next(
                    p for p in available_prices 
                    if p['price'] == best_price
                )
                
                result.append({
                    **brand_data,
                    'bestPrice': best_price,
                    'bestPlatform': best_platform,
                    'availableOn': len(available_prices)
                })
        
        return sorted(result, key=lambda x: x['bestPrice'])
    
    def display_results(self, products: List[Dict], query: str, elapsed: float):
        """Display results in terminal"""
        
        console.print(f"\n[cyan]Completed in {elapsed:.1f}s[/cyan]\n")
        
        console.print(Panel.fit(
            f"[bold cyan]PRICE COMPARISON RESULTS[/bold cyan]\n"
            f"Found {len(products)} brands",
            border_style="cyan"
        ))
        
        if not products:
            console.print("[red]No products found. Try a different search term.[/red]\n")
            return
        
        for idx, product in enumerate(products, 1):
            table = Table(show_header=False, box=None, padding=(0, 2))
            
            table.add_row(
                f"[bold]{idx}. {product['brand']}[/bold]",
                f"[bold green]₹{product['bestPrice']}[/bold green]"
            )
            
            table.add_row(
                f"   {product['name'][:60]}...",
                f"on {product['bestPlatform']['platform'].title()}"
            )
            
            table.add_row("", "")
            table.add_row("   [dim]Price Breakdown:[/dim]", "")
            
            for price_data in sorted(product['prices'], key=lambda x: x['price']):
                status = "✓" if price_data['available'] else "✗"
                color = "green" if price_data['price'] == product['bestPrice'] else "white"
                
                table.add_row(
                    f"   {status} {price_data['platform'].title().ljust(12)}",
                    f"[{color}]₹{price_data['price']}[/{color}]"
                )
            
            console.print(table)
            console.print()
    
    def save_results(self, query: str, products: List[Dict]):
        """Save results to JSON"""
        import os
        os.makedirs('output', exist_ok=True)
        
        filename = f"output/results_{query.replace(' ', '_')}_{int(time.time())}.json"
        
        output = {
            'query': query,
            'timestamp': datetime.now().isoformat(),
            'totalBrands': len(products),
            'results': products
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        console.print(f"[yellow]💾 Results saved to {filename}[/yellow]\n")
    
    def close(self):
        """Close browser"""
        # Browser is created per-search using a context manager; only close if present
        try:
            if hasattr(self, 'browser') and self.browser:
                try:
                    self.browser.close()
                except Exception:
                    pass
        except Exception:
            pass

        console.print("[cyan][INFO][/cyan] Browser closed")


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Main CLI"""
    
    console.print(Panel.fit(
        "[bold cyan]PRICE COMPARISON SCRAPER[/bold cyan]\n"
        "Powered by Camoufox Anti-Detect Browser\n\n"
        "[dim]Commands: Type product name or 'exit' to quit[/dim]",
        border_style="cyan"
    ))
    
    scraper = None
    
    try:
        scraper = PriceComparisonScraper(headless=False)  # Set to True for headless
        
        while True:
            query = Prompt.ask("\n[cyan]Enter product name[/cyan]").strip()
            
            if query.lower() == 'exit':
                console.print("\n[yellow]👋 Thank you for using Price Comparison Scraper![/yellow]\n")
                break
            
            if not query:
                console.print("[red]Please enter a product name[/red]")
                continue
            
            scraper.search_all_platforms(query)
    
    except KeyboardInterrupt:
        console.print("\n\n[yellow]⚠️  Interrupted by user[/yellow]")
    
    except Exception as e:
        console.print(f"\n[red]Fatal error: {e}[/red]")
    
    finally:
        if scraper:
            scraper.close()


if __name__ == '__main__':
    main()
