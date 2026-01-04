import scrapy
from scrapy_playwright.page import PageMethod
from fresh_picks.items import ProductItem
import re

class InstamartSpider(scrapy.Spider):
    name = "instamart"
    allowed_domains = ["swiggy.com"]
    
    def start_requests(self):
        query = getattr(self, "query", "milk")
        url = f"https://www.swiggy.com/instamart/search?query={query}"
        
        yield scrapy.Request(
            url,
            meta=dict(
                playwright=True,
                playwright_include_page=True,
                playwright_context_kwargs={
                    "viewport": {"width": 390, "height": 844},
                    "is_mobile": True,
                    "has_touch": True,
                    "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
                },
                playwright_page_methods=[
                    PageMethod("wait_for_timeout", 5000),
                ],
            ),
            callback=self.parse
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        
        try:
            # Geolocation Spoofing
            context = page.context
            try:
                # Bangalore coords for Instamart
                lat = 12.9716
                lng = 77.5946
                await context.grant_permissions(['geolocation'], origin=response.url)
                await context.set_geolocation({'latitude': lat, 'longitude': lng})
                
                # Scroll to load lazy-loaded products
                await page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
                await page.wait_for_timeout(3000)
                
                # Take screenshot and HTML dump for debug
                await page.screenshot(path="instamart_debug.png")
                html_debug = await page.content()
                with open("instamart_debug.html", "w") as f:
                    f.write(html_debug)
            except Exception as e:
                self.logger.warning(f"Geolocation/Scroll setup failed: {e}")

            html_content = await page.content()
            selector = scrapy.Selector(text=html_content)
             
            # Heuristic: Find text nodes with ₹
            price_elements = selector.xpath('//text()[contains(., "₹")]/parent::*')
            
            seen_names = set()
            self.logger.info(f"Found {len(price_elements)} potential price elements")

            for price_el in price_elements:
                try:
                    price_text = "".join(price_el.css('::text').getall())
                    if not price_text: continue
                    
                    price_match = re.search(r'₹\s*([\d,]+)', price_text)
                    if not price_match: continue
                        
                    price = float(price_match.group(1).replace(',', ''))
                    if price < 5: continue
                    
                    # Traverse up
                    container = price_el
                    product_image = None
                    product_name = None
                    
                    # Search for container (increased depth)
                    for _ in range(12):
                        container = container.xpath('..')
                        if not container or container.root is None: break
                        
                        # Try to find image
                        imgs = container.css('img')
                        for img in imgs:
                            src = img.attrib.get('src', '')
                            alt = img.attrib.get('alt', '')
                            if src and not 'svg' in src:
                                product_image = src
                                if alt and len(alt) > 3:
                                    product_name = alt
                                break
                        
                        if product_image and product_name: break
                    
                    if product_name and product_name not in seen_names:
                        seen_names.add(product_name)
                        item = ProductItem()
                        item['name'] = product_name
                        item['price'] = price
                        item['image'] = product_image
                        item['platform'] = 'instamart'
                        item['url'] = response.url
                        yield item

                except Exception as loop_e:
                    self.logger.error(f"Error in product loop: {loop_e}")
                    
        except Exception as e:
             self.logger.error(f"Spider Error: {e}")
             
        finally:
            await page.close()
