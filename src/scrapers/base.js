// src/scrapers/base.js
class BaseScraper {
  constructor(platformConfig) {
    this.platform = platformConfig;
    this.browser = null;
    this.page = null;
  }

  async init() {
    // Initialize browser and page
    console.log(`${this.platform.name} scraper initialized`);
  }

  async scrape(query) {
    throw new Error('Scrape method must be implemented by subclasses');
  }

  async close() {
    if (this.page) {
      await this.page.close();
    }
    if (this.browser) {
      await this.browser.close();
    }
  }

  async randomDelay(min, max) {
    const delay = Math.floor(Math.random() * (max - min + 1)) + min;
    return new Promise(resolve => setTimeout(resolve, delay));
  }

  // Extract brand from product name
  extractBrand(productName) {
    const commonBrands = [
      'Amul', 'Nandini', 'Mother Dairy', 'Heritage', 'Arokya',
      'Britannia', 'Parle', 'Nestle', 'Cadbury', 'ITC',
      'Tata', 'Haldiram', 'MTR', 'Dabur', 'Patanjali',
      'Kwality', 'Govardhan', 'Milky Mist', 'Aavin'
    ];

    const name = productName.toUpperCase();
    for (const brand of commonBrands) {
      if (name.includes(brand.toUpperCase())) {
        return brand;
      }
    }

    return productName.split(' ')[0];
  }
}

module.exports = BaseScraper;