const path = require('path');
const fs = require('fs/promises');
const BlinkitScraper = require('./src/scrapers/blinkit');
const ZeptoScraper = require('./src/scrapers/zepto');
const BigBasketScraper = require('./src/scrapers/bigbasket');
const InstamartScraper = require('./src/scrapers/instamart');
const Grouper = require('./src/utils/grouper');
const Logger = require('./src/utils/logger');
const config = require('./src/config/platforms');

async function run(query = 'milk') {
  Logger.printHeader();
  Logger.info(`Running smoke test for query: ${query}`);

  const scrapers = {
    blinkit: new BlinkitScraper(),
    zepto: new ZeptoScraper(),
    bigbasket: new BigBasketScraper(),
    instamart: new InstamartScraper()
  };

  const results = {};

  // Run scrapers sequentially to be gentle
  for (const [key, scraper] of Object.entries(scrapers)) {
    try {
      Logger.fetching(scraper.platform.name);
      await scraper.randomDelay(1000, 2000);
      const start = Date.now();
      const products = await scraper.scrape(query);
      const duration = ((Date.now() - start) / 1000).toFixed(1);
      Logger.fetched(scraper.platform.name, products.length, duration);
      results[key] = { success: true, products, duration: parseFloat(duration) };
    } catch (err) {
      Logger.failed(scraper.platform.name, err.message || String(err));
      results[key] = { success: false, error: err.message || String(err), duration: 0 };
    } finally {
      try {
        await scraper.close();
      } catch (e) {
        // ignore
      }
    }
  }

  // Aggregate
  const allProducts = [];
  const platformStatus = {};
  for (const [platform, res] of Object.entries(results)) {
    if (res.success) {
      allProducts.push(...res.products);
      platformStatus[platform] = { success: true, count: res.products.length, duration: res.duration };
    } else {
      platformStatus[platform] = { success: false, error: res.error, duration: res.duration };
    }
  }

  const grouped = Grouper.groupByBrand(allProducts);

  const outputDir = path.join(__dirname, 'output');
  await fs.mkdir(outputDir, { recursive: true });
  const outPath = path.join(outputDir, 'results.json');

  const output = {
    query,
    timestamp: new Date().toISOString(),
    totalProducts: allProducts.length,
    totalBrands: grouped.length,
    platformStatus,
    results: grouped
  };

  await fs.writeFile(outPath, JSON.stringify(output, null, 2));
  Logger.success(`Saved results to ${outPath}`);
  Logger.info('Smoke test completed');
}

// Run with command line arg if provided
const q = process.argv[2] || 'milk';
run(q).catch(err => {
  console.error('Smoke test failed:', err);
  process.exit(1);
});
