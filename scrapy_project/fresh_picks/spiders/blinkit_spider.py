import scrapy
from scrapy_playwright.page import PageMethod
from fresh_picks.items import ProductItem
import json
import re

class BlinkitSpider(scrapy.Spider):
    name = "blinkit"
    allowed_domains = ["blinkit.com"]
    
    def start_requests(self):
        query = getattr(self, "query", "milk")
        url = f"https://blinkit.com/s/?q={query}"
        
        yield scrapy.Request(
            url,
            meta=dict(
                playwright=True,
                playwright_include_page=True,
                playwright_page_methods=[
                    PageMethod("wait_for_timeout", 5000),
                ],
            ),
            callback=self.parse
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        
        # Scroll to load lazy-loaded products
        await page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
        await page.wait_for_timeout(3000)

        html_content = await page.content()
        
        # DEBUG: Save HTML and Screenshot
        with open("blinkit_debug.html", "w") as f:
            f.write(html_content)
        await page.screenshot(path="blinkit_debug.png")

        selector = scrapy.Selector(text=html_content)
        
        # Heuristic: Find text nodes with ₹
        price_elements = selector.xpath('//text()[contains(., "₹")]/parent::*')
        
        seen_names = set()
        self.logger.info(f"Found {len(price_elements)} potential price elements")
        
        for price_el in price_elements:
            try:
                # Get the core price text (strip 'ADD' or other buttons)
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
                    
                    # Try to find name in specific line-clamp class (Blinkit specific)
                    if not product_name:
                        name_candidate = container.css('.tw-line-clamp-2::text').get()
                        if name_candidate and len(name_candidate) > 5:
                            product_name = name_candidate.strip()

                    # Try to find image
                    imgs = container.css('img')
                    for img in imgs:
                        src = img.attrib.get('src', '')
                        alt = img.attrib.get('alt', '')
                        # Heuristic to pick the largest/main product image
                        if src and not 'svg' in src and not 'icon' in src:
                            product_image = src
                            if alt and len(alt) > 3 and alt != 'undefined':
                                product_name = alt
                            break
                    
                    if product_image and product_name: break

                # Robust Fallback for name if still missing
                if not product_name:
                    # Look for any relatively long text node in the ancestor card
                    card = price_el.xpath('ancestor::div[contains(@class, "indigo-050") or contains(@class, "product")][1]')
                    if not card:
                        card = price_el.xpath('ancestor::div[position() < 10][1]')
                    
                    if card:
                        texts = card.xpath('.//text()').getall()
                        for t in texts:
                            t = t.strip()
                            # Name is usually the longest text that's not price, mins, or OFF
                            if len(t) > 10 and '₹' not in t and 'ADD' not in t and 'mins' not in t and '%' not in t:
                                product_name = t
                                break

                if product_name and product_name not in seen_names:
                    seen_names.add(product_name)
                    item = ProductItem()
                    item['name'] = product_name
                    item['price'] = price
                    item['image'] = product_image
                    item['platform'] = 'blinkit'
                    item['url'] = response.url
                    yield item

            except Exception as e:
                self.logger.error(f"Error parsing product: {e}")
        
        await page.close()
