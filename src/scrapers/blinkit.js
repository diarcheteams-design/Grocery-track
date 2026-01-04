// src/scrapers/blinkit.js
const BaseScraper = require('./base');
const axios = require('axios');
const cheerio = require('cheerio');

class BlinkitScraper extends BaseScraper {
  constructor() {
    super({
      name: 'Blinkit',
      baseUrl: 'https://blinkit.com',
      searchUrl: 'https://blinkit.com/s/?q=',
      color: '\x1b[33m' // Yellow
    });
  }

  async scrape(query) {
    console.log(`[${this.platform.name}] Fetching...`);
    
    try {
      const url = `${this.platform.searchUrl}${encodeURIComponent(query)}`;
      const response = await axios.get(url, {
        headers: {
          'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
          'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
          'Accept-Language': 'en-US,en;q=0.9',
          'Accept-Encoding': 'gzip, deflate, br',
          'Connection': 'keep-alive',
          'Upgrade-Insecure-Requests': '1',
          'Cache-Control': 'max-age=0'
        },
        timeout: 15000
      });
      
      const $ = cheerio.load(response.data);
      const products = [];

      // Extract products using multiple selectors to handle different page structures
      const selectors = [
        'div[data-testid*="product"]',
        'div[class*="Product"]',
        'div[class*="product"]',
        'article'
      ];

      let found = false;
      for (const selector of selectors) {
        $(selector).each((i, elem) => {
          if (i >= 10) return false; // Limit to 10 products

          try {
            const $elem = $(elem);
            const name = $elem.find('div[class*="name"], h3, a[class*="title"]').first().text().trim();
            const priceText = $elem.find('div[class*="price"], span[class*="price"]').first().text().trim();
            const price = parseFloat(priceText.replace(/[^\d.]/g, ''));
            const image = $elem.find('img').first().attr('src') || '';
            const available = !($elem.text() || '').toLowerCase().includes('out of stock');

            if (name && price > 0) {
              products.push({
                name,
                price,
                image,
                available,
                brand: this.extractBrand(name)
              });
              found = true;
            }
          } catch (e) {
            // Skip failed products
          }
        });

        if (found) break;
      }

      console.log(`[${this.platform.name}] Found ${products.length} products`);
      return products;
    } catch (error) {
      console.error(`[${this.platform.name}] Error: ${error.message}`);
      return [];
    }
  }
}

module.exports = BlinkitScraper;