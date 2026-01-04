import scrapy
from scrapy_playwright.page import PageMethod
from fresh_picks.items import ProductItem
import re

class BigbasketSpider(scrapy.Spider):
    name = "bigbasket"
    allowed_domains = ["bigbasket.com"]
    
    def start_requests(self):
        query = getattr(self, "query", "milk")
        url = f"https://www.bigbasket.com/ps/?q={query}"
        
        yield scrapy.Request(
            url,
            meta=dict(
                playwright=True,
                playwright_include_page=True,
                playwright_page_methods=[
                    # Wait for items to actually render (beyond shimmering)
                    PageMethod("wait_for_timeout", 8000), 
                    PageMethod("wait_for_selector", "ul.grid", timeout=10000),
                ],
            ),
            callback=self.parse
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        
        # Scroll to ensure rendering
        await page.evaluate("window.scrollBy(0, 1000)")
        await page.wait_for_timeout(2000)

        html_content = await page.content()
        
        # DEBUG: Save HTML and Screenshot
        with open("bigbasket_debug.html", "w") as f:
            f.write(html_content)
        await page.screenshot(path="bigbasket_debug.png")
        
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
                
                # BigBasket has very deep nesting
                for _ in range(15):
                    container = container.xpath('..')
                    if not container or container.root is None: break
                    
                    # Look for images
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
                    item['platform'] = 'bigbasket'
                    item['url'] = response.url
                    yield item

            except Exception as e:
                self.logger.error(f"Error parsing product: {e}")
        
        await page.close()
