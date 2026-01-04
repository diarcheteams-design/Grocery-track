// src/config/platforms.js
module.exports = {
  timeout: 30000,              // Request timeout (ms)
  maxProducts: 20,             // Max products per platform
  enableCaching: true,         // Cache results
  cacheExpiry: 300000,         // Cache expiry (5 min)
  headless: true,              // Puppeteer headless mode
  blockResources: true,        // Block images/css/fonts
  retryAttempts: 1,            // Retry failed requests
  retryDelay: 5000,            // Delay before retry (ms)
  parallelScraping: true,      // Scrape platforms in parallel
  saveResults: true,           // Save to results.json
  verboseLogging: false        // Show detailed logs
};