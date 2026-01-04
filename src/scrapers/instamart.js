// src/scrapers/instamart.js
const BaseScraper = require('./base');
const ocrScraper = require('./ocr_scraper');

class InstamartScraper extends BaseScraper {
  constructor() {
    super({
      name: 'Instamart',
      baseUrl: 'https://www.swiggy.com/instamart',
      searchUrl: 'https://www.swiggy.com/instamart/search?custom_back=true&query=',
      color: '\x1b[31m' // Red
    });
  }

  async scrape(query) {
    console.log(`[${this.platform.name}] Fetching (via OCR Scraper)...`);

    // Default location (could be passed in future if BaseScraper supports it)
    const location = { lat: 28.6139, lng: 77.2090 }; // Delhi default

    try {
      const result = await ocrScraper.scrapeInstamart(query, location);

      if (result.success) {
        // Map to expected format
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

module.exports = InstamartScraper;