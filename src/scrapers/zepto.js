// src/scrapers/zepto.js
const BaseScraper = require('./base');
const axios = require('axios');
const cheerio = require('cheerio');

class ZeptoScraper extends BaseScraper {
  constructor() {
    super({
      name: 'Zepto',
      baseUrl: 'https://www.zepto.com',
      searchUrl: 'https://www.zepto.com/search?query=',
      color: '\x1b[34m' // Blue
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
      
      const html = response.data;
      const products = [];

      // Try to extract from JSON in script tags first
      const jsonRegex = /"products"\s*:\s*(\[.*?\])/gs;
      const matches = html.match(jsonRegex);

      if (matches) {
        try {
          const jsonStr = matches[0].replace(/"products"\s*:\s*/, '');
          const productsData = JSON.parse(jsonStr);

          productsData.slice(0, 10).forEach(product => {
            products.push({
              name: product.name || '',
              price: parseFloat(product.price || 0),
              image: product.image_url || product.image || '',
              available: product.in_stock !== false,
              brand: this.extractBrand(product.name || '')
            });
          });
        } catch (e) {
          // If JSON parsing fails, fall back to cheerio
          const $ = cheerio.load(html);
          $('div[class*="product"]').slice(0, 10).each((i, elem) => {
            const $elem = $(elem);
            const name = $elem.find('h3, div[class*="name"]').text().trim();
            const priceText = $elem.find('span[class*="price"]').text().trim();
            const price = parseFloat(priceText.replace(/[^\d.]/g, ''));

            if (name && price > 0) {
              products.push({
                name,
                price,
                image: $elem.find('img').attr('src') || '',
                available: true,
                brand: this.extractBrand(name)
              });
            }
          });
        }
      } else {
        // Fallback to cheerio if no JSON found
        const $ = cheerio.load(html);
        $('div[class*="product"]').slice(0, 10).each((i, elem) => {
          const $elem = $(elem);
          const name = $elem.find('h3, div[class*="name"]').text().trim();
          const priceText = $elem.find('span[class*="price"]').text().trim();
          const price = parseFloat(priceText.replace(/[^\d.]/g, ''));

          if (name && price > 0) {
            products.push({
              name,
              price,
              image: $elem.find('img').attr('src') || '',
              available: true,
              brand: this.extractBrand(name)
            });
          }
        });
      }

      console.log(`[${this.platform.name}] Found ${products.length} products`);
      return products;
    } catch (error) {
      console.error(`[${this.platform.name}] Error: ${error.message}`);
      return [];
    }
  }
}

module.exports = ZeptoScraper;