// src/scrapers/bigbasket.js
const BaseScraper = require('./base');
const ocrScraper = require('./ocr_scraper');

class BigBasketScraper extends BaseScraper {
  constructor() {
    super({
      name: 'BigBasket',
      baseUrl: 'https://www.bigbasket.com',
      searchUrl: 'https://www.bigbasket.com/ps/?q=',
      color: '\x1b[32m' // Green
    });
  }

  async scrape(query) {
    console.log(`[${this.platform.name}] Fetching (via OCR Scraper)...`);

    // Default location (could be passed in future if BaseScraper supports it)
    const location = { lat: 28.6139, lng: 77.2090 }; // Delhi default

    try {
      const result = await ocrScraper.scrapeBigBasket(query, location);

      if (result.success) {
        // Map to expected format if needed (ocr_scraper now returns compatible format)
        // Expected: { name, price, image, available, brand }
        // OCR returns: { name, price, image, confidence, method, platform }

        const products = result.data.map(p => ({
          ...p,
          available: true,
          brand: this.extractBrand(p.name)
        }));

        console.log(`[${this.platform.name}] Found ${products.length} products`);
        return products;
      } else {
        console.error(`[${this.platform.name}] OCR Scraper failed: ${result.error}`);
        return [];
      }
    } catch (error) {
      console.error(`[${this.platform.name}] Error: ${error.message}`);
      return [];
    }
  }
}

module.exports = BigBasketScraper;