// backend/index.js
const readline = require('readline');
const axios = require('axios');
const cheerio = require('cheerio');

// Terminal interface setup
const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout
});

// Color codes for terminal
const colors = {
  reset: '\x1b[0m',
  bright: '\x1b[1m',
  green: '\x1b[32m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  red: '\x1b[31m',
  cyan: '\x1b[36m'
};

// Platform configurations
const platforms = {
  blinkit: {
    name: 'Blinkit',
    // Use query param form for Blinkit searches
    baseUrl: 'https://blinkit.com/s/?q=',
    color: colors.yellow
  },
  zepto: {
    name: 'Zepto',
    // Use new query param form
    baseUrl: 'https://www.zepto.com/search?query=',
    color: colors.blue
  },
  bigbasket: {
    name: 'BigBasket',
    baseUrl: 'https://www.bigbasket.com/ps/?q=',
    color: colors.green
  },
  instamart: {
    name: 'Instamart',
    baseUrl: 'https://www.swiggy.com/instamart/search?custom_back=true&query=',
    color: colors.red
  }
};

// Create axios instance with browser-like headers
const createAxiosInstance = () => {
  return axios.create({
    timeout: 15000,
    headers: {
      'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
      'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
      'Accept-Language': 'en-US,en;q=0.9',
      'Accept-Encoding': 'gzip, deflate, br',
      'Connection': 'keep-alive',
      'Upgrade-Insecure-Requests': '1',
      'Cache-Control': 'max-age=0'
    }
  });
};

// Extract brand from product name
const extractBrand = (productName) => {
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
};

// Scrape Blinkit
async function scrapeBlinkit(query) {
  console.log(`${colors.yellow}[Blinkit]${colors.reset} Fetching...`);
  
  try {
    const url = `${platforms.blinkit.baseUrl}${encodeURIComponent(query)}`;
    const axiosInstance = createAxiosInstance();
    const response = await axiosInstance.get(url);
    const $ = cheerio.load(response.data);
    
    const products = [];
    
    // Blinkit uses various class names, let's try multiple selectors
    const productSelectors = [
      'div[class*="Product__"]',
      'div[class*="product"]',
      'div[data-testid*="product"]',
      'article'
    ];
    
    let found = false;
    for (const selector of productSelectors) {
      $(selector).each((i, elem) => {
        if (i >= 10) return false; // Limit to 10 products
        
        try {
          const $elem = $(elem);
          const name = $elem.find('div[class*="name"], h3, a[class*="title"]').first().text().trim();
          const priceText = $elem.find('div[class*="price"], span[class*="price"]').first().text().trim();
          const price = parseFloat(priceText.replace(/[^\d.]/g, ''));
          const image = $elem.find('img').first().attr('src') || '';
          const available = !$elem.text().toLowerCase().includes('out of stock');
          
          if (name && price > 0) {
            products.push({
              name,
              price,
              image,
              available,
              brand: extractBrand(name)
            });
            found = true;
          }
        } catch (e) {
          // Skip failed products
        }
      });
      
      if (found) break;
    }
    
    console.log(`${colors.yellow}[Blinkit]${colors.reset} Found ${products.length} products`);
    return products;
    
  } catch (error) {
    console.error(`${colors.yellow}[Blinkit]${colors.reset} Error: ${error.message}`);
    return [];
  }
}

// Scrape Zepto
async function scrapeZepto(query) {
  console.log(`${colors.blue}[Zepto]${colors.reset} Fetching...`);
  
  try {
    const url = `${platforms.zepto.baseUrl}${encodeURIComponent(query)}`;
    const axiosInstance = createAxiosInstance();
    const response = await axiosInstance.get(url);
    const html = response.data;
    
    const products = [];
    
    // Zepto often loads data via JSON in script tags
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
            brand: extractBrand(product.name || '')
          });
        });
      } catch (e) {
        // If JSON parsing fails, try cheerio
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
              brand: extractBrand(name)
            });
          }
        });
      }
    }
    
    console.log(`${colors.blue}[Zepto]${colors.reset} Found ${products.length} products`);
    return products;
    
  } catch (error) {
    console.error(`${colors.blue}[Zepto]${colors.reset} Error: ${error.message}`);
    return [];
  }
}

// Scrape BigBasket
async function scrapeBigBasket(query) {
  console.log(`${colors.green}[BigBasket]${colors.reset} Fetching...`);
  
  try {
    const url = `${platforms.bigbasket.baseUrl}${encodeURIComponent(query)}`;
    const axiosInstance = createAxiosInstance();
    const response = await axiosInstance.get(url);
    const $ = cheerio.load(response.data);
    
    const products = [];
    
    $('div[class*="product"], li[class*="product"]').slice(0, 10).each((i, elem) => {
      try {
        const $elem = $(elem);
        const name = $elem.find('h3, a[class*="title"], div[class*="name"]').first().text().trim();
        const priceText = $elem.find('span[class*="discnt"], span[class*="price"]').first().text().trim();
        const price = parseFloat(priceText.replace(/[^\d.]/g, ''));
        const image = $elem.find('img').first().attr('src') || '';
        const available = !$elem.text().toLowerCase().includes('out of stock');
        
        if (name && price > 0) {
          products.push({
            name,
            price,
            image,
            available,
            brand: extractBrand(name)
          });
        }
      } catch (e) {
        // Skip failed products
      }
    });
    
    console.log(`${colors.green}[BigBasket]${colors.reset} Found ${products.length} products`);
    return products;
    
  } catch (error) {
    console.error(`${colors.green}[BigBasket]${colors.reset} Error: ${error.message}`);
    return [];
  }
}

// Scrape Instamart
async function scrapeInstamart(query) {
  console.log(`${colors.red}[Instamart]${colors.reset} Fetching...`);
  
  try {
    const url = `${platforms.instamart.baseUrl}${encodeURIComponent(query)}`;
    const axiosInstance = createAxiosInstance();
    const response = await axiosInstance.get(url);
    const html = response.data;
    
    const products = [];
    
    // Swiggy Instamart loads data via JavaScript
    const scriptRegex = /<script[^>]*>([^<]*ITEM_LIST[^<]*)<\/script>/gs;
    const matches = html.match(scriptRegex);
    
    if (matches) {
      matches.forEach(match => {
        try {
          const jsonMatch = match.match(/\[{.*?"name".*?}\]/s);
          if (jsonMatch) {
            const items = JSON.parse(jsonMatch[0]);
            items.slice(0, 10).forEach(item => {
              products.push({
                name: item.name || '',
                price: item.price ? item.price / 100 : 0,
                image: item.image_id || '',
                available: item.in_stock !== false,
                brand: extractBrand(item.name || '')
              });
            });
          }
        } catch (e) {
          // Skip invalid JSON
        }
      });
    }
    
    console.log(`${colors.red}[Instamart]${colors.reset} Found ${products.length} products`);
    return products;
    
  } catch (error) {
    console.error(`${colors.red}[Instamart]${colors.reset} Error: ${error.message}`);
    return [];
  }
}

// Group products by brand
function groupByBrand(allProducts) {
  const brandMap = {};
  
  Object.entries(allProducts).forEach(([platform, products]) => {
    products.forEach(product => {
      const brand = product.brand;
      
      if (!brandMap[brand]) {
        brandMap[brand] = {
          brand,
          name: product.name,
          prices: []
        };
      }
      
      brandMap[brand].prices.push({
        platform,
        platformName: platforms[platform].name,
        price: product.price,
        available: product.available,
        url: platforms[platform].baseUrl
      });
    });
  });
  
  // Calculate best price for each brand
  return Object.values(brandMap).map(item => {
    const availablePrices = item.prices.filter(p => p.available && p.price > 0);
    const bestPrice = availablePrices.length > 0 
      ? Math.min(...availablePrices.map(p => p.price))
      : 0;
    
    const bestPlatform = item.prices.find(p => p.price === bestPrice && p.available);
    
    return {
      ...item,
      bestPrice,
      bestPlatform: bestPlatform || item.prices[0]
    };
  }).sort((a, b) => a.bestPrice - b.bestPrice);
}

// Display results in terminal
function displayResults(groupedProducts) {
  console.log('\n' + '='.repeat(80));
  console.log(`${colors.bright}${colors.cyan}PRICE COMPARISON RESULTS${colors.reset}`);
  console.log('='.repeat(80) + '\n');
  
  if (groupedProducts.length === 0) {
    console.log(`${colors.red}No products found. Try a different search term.${colors.reset}\n`);
    return;
  }
  
  groupedProducts.forEach((product, idx) => {
    console.log(`${colors.bright}${idx + 1}. ${product.brand}${colors.reset}`);
    console.log(`   Product: ${product.name.substring(0, 60)}...`);
    console.log(`   ${colors.green}Best Price: ₹${product.bestPrice}${colors.reset}`);
    console.log(`   Available on: ${product.bestPlatform.platformName}`);
    console.log(`   \nPrice Breakdown:`);
    
    product.prices
      .sort((a, b) => a.price - b.price)
      .forEach(p => {
        const statusColor = p.available ? colors.green : colors.red;
        const status = p.available ? '✓' : '✗';
        const priceColor = p.price === product.bestPrice ? colors.green : colors.reset;
        
        console.log(`      ${statusColor}${status}${colors.reset} ${p.platformName.padEnd(12)} ${priceColor}₹${p.price}${colors.reset}`);
      });
    
    console.log('');
  });
  
  console.log('='.repeat(80) + '\n');
}

// Main search function
async function searchProducts(query) {
  console.log(`\n${colors.cyan}Searching for: "${query}"${colors.reset}\n`);
  console.log('Fetching from all platforms...\n');
  
  const startTime = Date.now();
  
  // Fetch from all platforms in parallel
  const [blinkit, zepto, bigbasket, instamart] = await Promise.all([
    scrapeBlinkit(query).catch(() => []),
    scrapeZepto(query).catch(() => []),
    scrapeBigBasket(query).catch(() => []),
    scrapeInstamart(query).catch(() => [])
  ]);
  
  const allProducts = { blinkit, zepto, bigbasket, instamart };
  const grouped = groupByBrand(allProducts);
  
  const endTime = Date.now();
  console.log(`\n${colors.cyan}Completed in ${((endTime - startTime) / 1000).toFixed(2)}s${colors.reset}`);
  
  displayResults(grouped);
  
  // Also save to JSON file for frontend consumption
  const fs = require('fs');
  fs.writeFileSync(
    'results.json',
    JSON.stringify({ query, timestamp: new Date().toISOString(), results: grouped }, null, 2)
  );
  console.log(`${colors.yellow}Results saved to results.json${colors.reset}\n`);
}

// Interactive CLI
function startCLI() {
  console.log(`${colors.bright}${colors.cyan}`);
  console.log('╔════════════════════════════════════════════════════════════╗');
  console.log('║          PRICE COMPARISON SCRAPER - BACKEND                ║');
  console.log('║  Compare prices across Blinkit, Zepto, BigBasket, etc.    ║');
  console.log('╚════════════════════════════════════════════════════════════╝');
  console.log(colors.reset);
  
  const askQuestion = () => {
    rl.question(`\n${colors.cyan}Enter product name (or 'exit' to quit): ${colors.reset}`, async (answer) => {
      const query = answer.trim();
      
      if (query.toLowerCase() === 'exit') {
        console.log(`\n${colors.yellow}Thank you for using Price Comparison Scraper!${colors.reset}\n`);
        rl.close();
        process.exit(0);
      }
      
      if (!query) {
        console.log(`${colors.red}Please enter a product name.${colors.reset}`);
        askQuestion();
        return;
      }
      
      await searchProducts(query);
      askQuestion();
    });
  };
  
  askQuestion();
}

// Start the CLI
startCLI();