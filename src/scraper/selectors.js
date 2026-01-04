const platformSelectors = {
    blinkit: {
        // Updated based on actual HTML dump
        productCard: 'div[role="button"][id]',
        fallback: 'div.Product__UpdatedPlpContainer',
        image: ['img', 'img.tw-transition-opacity'],
        name: ['div.tw-line-clamp-2', 'div.Product__ProductName'],
        price: ['div.tw-text-200.tw-font-semibold', 'div.Product__UpdatedPrice'],
        mrp: ['div.tw-line-through', 'div.Product__MrpText'],
        unit: ['div.tw-text-200.tw-font-medium', 'div.Product__Unit'],
        buildUrl: (query) => `https://blinkit.com/s/?q=${encodeURIComponent(query)}`
    },

    zepto: {
        productCard: 'div[data-testid="product-card"]',
        fallback: 'a[href*="/product/"]',
        image: ['img[alt]', 'img'],
        name: ['h5[data-testid="product-card-name"]', 'h4', 'h5'],
        price: ['span[data-testid="product-card-price"]', 'h4'],
        mrp: ['span.line-through'],
        unit: ['span[data-testid="product-card-quantity"]'],
        buildUrl: (query) => `https://zeptonow.com/search?query=${encodeURIComponent(query)}`
    },

    bigbasket: {
        productCard: 'div[qa="product"]',
        fallback: 'div.SKUDeck___StyledDiv',
        image: ['img'],
        name: ['h3', 'a'],
        price: ['span.Pricing___StyledLabel', 'span.Label-sc-15v1nk5-0'],
        mrp: ['span.Pricing___StyledLabel2'],
        unit: ['span.PackSize___StyledLabel'],
        buildUrl: (query) => `https://www.bigbasket.com/ps/?q=${encodeURIComponent(query)}`
    },

    instamart: {
        productCard: 'div[data-testid="product_card"]',
        fallback: 'a[href*="/instamart/item/"]',
        image: ['img'],
        name: ['div[data-testid="product_name"]'],
        price: ['div[data-testid="product_price"]'],
        mrp: ['div[data-testid="product_mrp"]'],
        unit: ['div[data-testid="product_weight"]'],
        buildUrl: (query) => `https://www.swiggy.com/instamart/search?custom_back=true&query=${encodeURIComponent(query)}`
    }
};

module.exports = { platformSelectors };
