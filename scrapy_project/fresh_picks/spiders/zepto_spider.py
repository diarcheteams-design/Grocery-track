import scrapy
from scrapy_playwright.page import PageMethod
from fresh_picks.items import ProductItem
import re

class ZeptoSpider(scrapy.Spider):
    name = "zepto"
    allowed_domains = ["zeptonow.com"]
    
    def start_requests(self):
        query = getattr(self, "query", "milk")
        url = f"https://zeptonow.com/search?query={query}"
        
        yield scrapy.Request(
            url,
            meta=dict(
                playwright=True,
                playwright_include_page=True, 
                playwright_page_methods=[
                    # Wait for network idle or specific element to ensure hydration
                    PageMethod("wait_for_timeout", 5000), 
                ],
            ),
            callback=self.parse
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        
        try:
            # Geolocation Spoofing (Critical)
            context = page.context
            
            # Note: Permissions might need to be set at context creation in settings
            # But we try runtime grant here
            try:
                await context.grant_permissions(['geolocation'], origin=response.url)
                await page.set_geolocation({'latitude': 28.4652, 'longitude': 77.0616})
            except Exception as e:
                self.logger.warning(f"Geolocation setup failed: {e}")

            html_content = await page.content()
            selector = scrapy.Selector(text=html_content)
            
            # Find product containers (divs that contain ₹)
            price_elements = selector.xpath('//text()[contains(., "₹")]/parent::*')
            
            seen_names = set()
            
            self.logger.info(f"Found {len(price_elements)} potential price elements")

            for price_el in price_elements:
                try:
                    price_text = price_el.css('::text').get()
                    if not price_text: continue
                    
                    price_match = re.search(r'₹\s*([\d,]+)', price_text)
                    if not price_match: continue
                        
                    price = float(price_match.group(1).replace(',', ''))
                    if price < 5: continue
                    
                    # Traverse up to find container with Image
                    container = price_el
                    product_image = None
                    product_name = None
                    
                    for _ in range(5):
                        container = container.xpath('..')
                        if not container: break
                        
                        # Check for image in this container
                        imgs = container.css('img')
                        for img in imgs:
                            # Use attrib for safe access
                            src = img.attrib.get('src', '')
                            alt = img.attrib.get('alt', '')
                            
                            if src and not 'svg' in src and not 'icon' in src and len(alt) > 3:
                                product_image = src
                                product_name = alt
                                break
                        
                        if product_image: break
                    
                    if product_name and product_name not in seen_names:
                        seen_names.add(product_name)
                        
                        item = ProductItem()
                        item['name'] = product_name
                        item['price'] = price
                        item['image'] = product_image
                        item['platform'] = 'zepto'
                        item['url'] = response.url
                        
                        yield item
                except Exception as loop_e:
                    self.logger.error(f"Error in product loop: {loop_e}")
                    
        except Exception as e:
            import traceback
            self.logger.error(f"Spider Error: {e}")
            self.logger.error(traceback.format_exc())
            
        finally:
            await page.close()
