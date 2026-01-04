import scrapy

class ProductItem(scrapy.Item):
    name = scrapy.Field()
    price = scrapy.Field()
    original_price = scrapy.Field()
    quantity = scrapy.Field()
    image = scrapy.Field()
    platform = scrapy.Field()
    url = scrapy.Field()
    availability = scrapy.Field()
