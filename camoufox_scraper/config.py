# backend/camoufox_scraper/config.py

# Geolocation for spoofing
LOCATIONS = {
    "mumbai": {"latitude": 19.0760, "longitude": 72.8777},
    "delhi": {"latitude": 28.6139, "longitude": 77.2090},
    "bangalore": {"latitude": 12.9716, "longitude": 77.5946},
}

# --- SELECTORS ---
# Using a multi-layer selector strategy for robustness
SELECTORS = {
    'blinkit': {
        'search_input': [
            'input[class*="searchInput"]',
            'input[placeholder*="Search for"]'
        ],
        'product_card': [
            'div[class*="Product__ProductContainer"]',
            'div[data-testid="product-card"]',
            'div.product-card'
        ],
        'product_name': [
            'div[class*="Product__UpdatedTitle"]',
            'div[class*="product-title"]',
            'h3.product-name'
        ],
        'price': [
            'div[class*="Product__UpdatedPriceAndAtcContainer"]',
            'span[class*="product-price"]',
            'div.price'
        ],
        'image': [
            'img[class*="Product__UpdatedPlpImage"]',
            'img.product-image'
        ],
        'out_of_stock': [
            'div[class*="Product__OutOfStock"]',
            'div[class*="out-of-stock-tag"]'
        ]
    },
    'zepto': {
        # TODO: Add Zepto selectors
    },
    'bigbasket': {
        # TODO: Add BigBasket selectors
    },
    'instamart': {
        # TODO: Add Instamart selectors
    }
}
