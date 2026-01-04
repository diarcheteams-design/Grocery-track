const readlineSync = require('readline-sync');
const fs = require('fs').promises;
const path = require('path');
const moment = require('moment');

// Import scrapers
const BlinkitScraper = require('./scrapers/blinkit');
const ZeptoScraper = require('./scrapers/zepto');
const BigBasketScraper = require('./scrapers/bigbasket');
const InstamartScraper = require('./scrapers/instamart');

// Import utilities
const Logger = require('./utils/logger');
const Grouper = require('./utils/grouper');
const config = require('./config/platforms');

class PriceComparisonApp {
  constructor() {
    this.scrapers = {
      blinkit: new BlinkitScraper(),
      zepto: new ZeptoScraper(),
      bigbasket: new BigBasketScraper(),
      instamart: new InstamartScraper()
    };
    
    this.searchHistory = [];
  }

  async start() {
    Logger.printHeader();
    
    while (true) {
      try {
        const query = readlineSync.question('\nEnter product name (or "exit" to quit): ');
        
        if (query.toLowerCase() === 'exit') {
          console.log('Thank you for using Price Comparison Scraper!');
          break;
        }
        
        if (query.toLowerCase() === 'history') {
          this.showHistory();
          continue;
        }
        
        if (query.toLowerCase() === 'clear') {
          console.clear();
          Logger.printHeader();
          continue;
        }
        
        if (query.toLowerCase() === 'help') {
          this.showHelp();
          continue;
        }
        
        if (query.trim() === '') {
          console.log('Please enter a valid product name.');
          continue;
        }
        // Ask the user if they want to allow location access for this search
        let geolocationOptions = { allow: false };
        try {
          const allowLocation = readlineSync.keyInYNStrict('Allow browser to access your location for this search? (y/n) ');
          if (allowLocation) {
            // Ask for coordinates (optional)
            const latInput = readlineSync.question('Enter latitude (press Enter to skip or use default): ');
            const lonInput = readlineSync.question('Enter longitude (press Enter to skip or use default): ');
            geolocationOptions = {
              allow: true,
              latitude: latInput.trim() === '' ? undefined : parseFloat(latInput.trim()),
              longitude: lonInput.trim() === '' ? undefined : parseFloat(lonInput.trim())
            };
          }
        } catch (e) {
          // If readline-sync isn't available in some environments, silently continue
          geolocationOptions = { allow: false };
        }

        // Store current geolocation options (used by scrapers)
        this.currentGeolocationOptions = geolocationOptions;

        await this.search(query);
        this.searchHistory.unshift({
          query,
          timestamp: new Date().toISOString()
        });
        
        // Keep only last 10 searches
        if (this.searchHistory.length > 10) {
          this.searchHistory = this.searchHistory.slice(0, 10);
        }
      } catch (error) {
        Logger.error(`Application error: ${error.message}`);
      }
    }
  }

  showHelp() {
    console.log(`
Available commands:
  • Search for products: Type any product name (e.g., "milk", "bread")
  • View history: Type "history" to see previous searches
  • Clear screen: Type "clear" to clear the terminal
  • Show help: Type "help" to see this message
  • Exit: Type "exit" to quit the application
    `);
  }

  async search(query) {
    console.log(`\nSearching for: "${query}"`);
    Logger.printSeparator();
    
    const startTime = Date.now();
    
    // Run scrapers in parallel if enabled
    let results;
    if (config.parallelScraping) {
      results = await this.runScrapersParallel(query);
    } else {
      results = await this.runScrapersSequential(query);
    }
    
    const duration = ((Date.now() - startTime) / 1000).toFixed(1);
    
    // Aggregate all products
    let allProducts = [];
    let platformStatus = {};
    
    for (const [platform, result] of Object.entries(results)) {
      if (result.success) {
        allProducts = allProducts.concat(result.products);
        platformStatus[platform] = {
          success: true,
          count: result.products.length,
          duration: result.duration
        };
      } else {
        platformStatus[platform] = {
          success: false,
          error: result.error,
          duration: result.duration
        };
      }
    }
    
    // Group products by brand and calculate best prices
    const groupedResults = Grouper.groupByBrand(allProducts);
    
    // Display results
    this.displayResults(groupedResults, platformStatus, allProducts.length, duration);
    
    // Save results to JSON
    await this.saveResults(query, groupedResults, platformStatus, allProducts.length, duration);
    
    console.log(`\nCompleted in ${duration}s | Results saved to output/results.json`);
  }

  async runScrapersWithRetry(scraper, query, platformName) {
    let attempt = 0;
    let lastError = null;
    
    while (attempt <= config.retryAttempts) {
      try {
        // Pass geolocation options from the app to the scraper instance
        try {
          scraper.geolocation = this.currentGeolocationOptions || { allow: false };
        } catch (e) {
          scraper.geolocation = { allow: false };
        }

        Logger.fetching(platformName);
        
        const startTime = Date.now();
        
        // Add random delay to avoid rate limiting
        await scraper.randomDelay(1000, 2000);
        
        const products = await scraper.scrape(query);
        const duration = ((Date.now() - startTime) / 1000).toFixed(1);
        
        Logger.fetched(platformName, products.length, duration);
        return { success: true, products, duration };
      } catch (error) {
        lastError = error;
        const duration = ((Date.now() - startTime) / 1000).toFixed(1);
        
        if (attempt < config.retryAttempts) {
          Logger.warn(`${platformName} failed, retrying in ${config.retryDelay/1000}s... (${error.message})`);
          await new Promise(resolve => setTimeout(resolve, config.retryDelay));
        } else {
          Logger.failed(platformName, error.message);
        }
        
        attempt++;
      }
    }
    
    // If all retries failed, return the last error
    return { success: false, error: lastError.message, duration: ((Date.now() - startTime) / 1000).toFixed(1) };
  }

  async runScrapersParallel(query) {
    const scraperPromises = Object.entries(this.scrapers).map(async ([platform, scraper]) => {
      const result = await this.runScrapersWithRetry(scraper, query, scraper.platform.name);
      return [platform, result];
    });
    
    const resultsArray = await Promise.all(scraperPromises);
    return Object.fromEntries(resultsArray);
  }

  async runScrapersSequential(query) {
    const results = {};
    
    for (const [platform, scraper] of Object.entries(this.scrapers)) {
      results[platform] = await this.runScrapersWithRetry(scraper, query, scraper.platform.name);
    }
    
    return results;
  }

  displayResults(results, platformStatus, totalProducts, duration) {
    Logger.printSeparator();
    Logger.printResultsHeader(totalProducts);
    
    if (results.length === 0) {
      console.log('No products found matching your search.\n');
      // Show which platforms were successful
      const successfulPlatforms = Object.entries(platformStatus)
        .filter(([_, status]) => status.success)
        .map(([platform, _]) => platform.charAt(0).toUpperCase() + platform.slice(1));
      
      if (successfulPlatforms.length > 0) {
        console.log(`Note: Products may be available on ${successfulPlatforms.join(', ')}, but none matched your search.`);
      }
      return;
    }
    
    results.forEach((product, index) => {
      Logger.printProductResult(product, index);
    });
  }

  async saveResults(query, results, platformStatus, totalProducts, duration) {
    const outputDir = path.join(__dirname, '..', 'output');
    const outputPath = path.join(outputDir, 'results.json');
    
    const output = {
      query,
      timestamp: new Date().toISOString(),
      totalProducts,
      totalBrands: [...new Set(results.map(r => r.brand))].length,
      duration: parseFloat(duration),
      platformStatus,
      results
    };
    
    try {
      // Ensure output directory exists
      await fs.mkdir(outputDir, { recursive: true });
      
      await fs.writeFile(outputPath, JSON.stringify(output, null, 2));
    } catch (error) {
      Logger.error(`Failed to save results: ${error.message}`);
    }
  }

  showHistory() {
    if (this.searchHistory.length === 0) {
      console.log('No search history yet.');
      return;
    }
    
    console.log('\nSearch History:');
    this.searchHistory.forEach((item, index) => {
      console.log(`${index + 1}. ${item.query} (${moment(item.timestamp).fromNow()})`);
    });
  }
}

// Initialize and start the app
const app = new PriceComparisonApp();

// Handle graceful shutdown
process.on('SIGINT', async () => {
  console.log('\nShutting down gracefully...');
  
  // Close all scrapers
  for (const scraper of Object.values(app.scrapers)) {
    try {
      await scraper.close();
    } catch (error) {
      // Ignore errors during cleanup
    }
  }
  
  process.exit(0);
});

app.start().catch(error => {
  console.error('Fatal error:', error);
  process.exit(1);
});