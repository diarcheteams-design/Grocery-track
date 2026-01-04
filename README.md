# Price Comparison Backend

A robust Node.js backend scraper that extracts product prices, availability, and details from Indian quick commerce platforms (Blinkit, Zepto, BigBasket, Instamart) and presents results in both terminal CLI and JSON format for frontend consumption.

## Features

- **Multi-platform scraping**: Supports Blinkit, Zepto, BigBasket, and Instamart
- **Brand recognition**: Intelligent extraction of Indian brands (Amul, Nandini, Britannia, etc.)
- **Price comparison**: Identifies best prices across platforms
- **Real-time data**: Fetches current prices and availability
- **CLI interface**: Interactive terminal interface with colored output
- **JSON export**: Results saved to JSON file for frontend consumption
- **Anti-bot measures**: Implements stealth techniques to avoid detection
- **Error handling**: Robust retry logic and error management

## Project Structure

```
backend/
├── src/
│   ├── index.js                 # Main CLI entry point
│   ├── scrapers/
│   │   ├── base.js             # Base scraper class
│   │   ├── blinkit.js          # Blinkit scraper
│   │   ├── zepto.js            # Zepto scraper
│   │   ├── bigbasket.js        # BigBasket scraper
│   │   └── instamart.js        # Instamart scraper
│   ├── utils/
│   │   ├── browser.js          # Puppeteer setup & stealth
│   │   ├── parser.js           # Brand extraction & normalization
│   │   ├── grouper.js          # Data aggregation logic
│   │   └── logger.js           # Colored terminal output
│   └── config/
│       ├── platforms.js        # Platform configurations
│       └── brands.js           # Brand recognition list
├── output/
│   └── results.json            # Generated results
├── package.json
└── README.md
```

## Installation

1. Navigate to the backend directory:
```bash
cd backend
```

2. Install dependencies:
```bash
npm install
```

## Usage

### Running the CLI Application

```bash
npm start
# or
node src/index.js
```

The application will start in interactive mode. You can:

- Enter product names to search (e.g., "milk", "bread", "eggs")
- Type "history" to see previous searches
- Type "clear" to clear the terminal
- Type "help" for available commands
- Type "exit" to quit the application

### Example Output

```
╔════════════════════════════════════════════════════════╗
║       PRICE COMPARISON SCRAPER v1.0                    ║
╚════════════════════════════════════════════════════════╝

Enter product name: milk

Searching for: "milk"
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[Blinkit] ⏳ Fetching...
[Blinkit] ✓ Found 8 products (2.3s)

[Zepto] ⏳ Fetching...
[Zepto] ✓ Found 12 products (3.1s)

[BigBasket] ⏳ Fetching...
[BigBasket] ✓ Found 6 products (2.8s)

[Instamart] ⏳ Fetching...
[Instamart] ✗ Failed (timeout)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                   RESULTS (26 products found)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. 🏆 Nandini Homogenised Toned Milk (1L)
   └─ Best Price: ₹54 on Instamart
   └─ Available: 3/4 platforms
   
   Price Breakdown:
   ✓ Instamart     ₹54  ⭐ LOWEST
   ✓ Blinkit       ₹56
   ✗ Zepto         ₹58  (Out of stock)
   ✓ BigBasket     ₹60

2. Amul Gold Full Cream Milk (1L)
   └─ Best Price: ₹65 on BigBasket
   └─ Available: 4/4 platforms
   
   Price Breakdown:
   ✓ BigBasket     ₹65  ⭐ LOWEST
   ✓ Zepto         ₹66
   ✓ Blinkit       ₹68
   ✓ Instamart     ₹70
```

## Configuration

The application can be configured via `src/config/platforms.js`:

```javascript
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
```

## JSON Output Format

Results are saved to `backend/output/results.json` in the following format:

```json
{
  "query": "milk",
  "timestamp": "2025-12-20T10:30:45.123Z",
  "totalProducts": 26,
  "totalBrands": 5,
  "platformStatus": {
    "blinkit": { "success": true, "count": 8, "duration": 2.3 },
    "zepto": { "success": true, "count": 12, "duration": 3.1 },
    "bigbasket": { "success": true, "count": 6, "duration": 2.8 },
    "instamart": { "success": false, "error": "timeout", "duration": 30 }
  },
  "results": [
    {
      "brand": "Nandini",
      "productName": "Nandini Homogenised Toned Milk",
      "unit": "1L",
      "bestPrice": 54,
      "bestPlatform": {
        "name": "Instamart",
        "price": 54,
        "url": "https://www.swiggy.com/instamart/...",
        "available": true
      },
      "availableOn": 3,
      "totalPlatforms": 4,
      "allPrices": [
        {
          "platform": "instamart",
          "platformName": "Instamart",
          "price": 54,
          "available": true,
          "url": "https://...",
          "image": "https://..."
        }
        // ... more platforms
      ],
      "savingsVsHighest": 16,
      "savingsPercentage": 26.67
    }
  ]
}
```

## Anti-Bot Measures

The application implements several techniques to avoid detection:

- Puppeteer stealth plugin
- Randomized delays between requests
- Resource blocking (images, CSS, fonts)
- Valid user-agent strings
- Rate limiting (max 2 requests per second per platform)

## Supported Platforms
- **Blinkit**: `https://blinkit.com/s/?q={query}`
- **Zepto**: `https://www.zepto.com/search?query={query}`
- **BigBasket**: `https://www.bigbasket.com/ps/?q={query}`
- **Instamart**: `https://www.swiggy.com/instamart/search?custom_back=true&query={query}`

## Supported Indian Brands

The application recognizes common Indian brands including:
Amul, Nandini, Mother Dairy, Heritage, Arokya, Britannia, Parle, Nestle, Cadbury, ITC, Tata, Haldiram, MTR, Dabur, Patanjali, Kwality, and many more.

## Development

To run in development mode with auto-restart:

```bash
npm run dev
```

## Troubleshooting

- If you encounter Puppeteer errors, ensure you have the necessary dependencies installed
- Some platforms may block requests from certain IP ranges - consider using proxies
- If scraping fails frequently, adjust the timeout and delay settings
- Some selectors may change over time due to platform updates

## Alternative: Camoufox (undetectable Firefox-based browser)

If you're still getting blocked by anti-bot protections, Camoufox is an option — it provides C++-level fingerprint spoofing and integrates with Playwright.

Install:

```bash
pip install camoufox[geoip]
playwright install firefox
```

Example (Python):

```python
from camoufox.sync_api import Camoufox

def scrape_with_camoufox(query):
  with Camoufox(headless=True) as browser:
    page = browser.new_page()
    url = f'https://blinkit.com/s/?q={query}'
    page.goto(url, wait_until='networkidle')
    page.wait_for_selector('[class*="Product"]', timeout=10000)
    products = page.evaluate('''() => {
      const items = [];
      document.querySelectorAll('[class*="Product"]').forEach((el, i) => {
        if (i < 10) {
          const name = el.querySelector('[class*="name"]')?.textContent;
          const price = el.querySelector('[class*="price"]')?.textContent;
          if (name && price) {
            items.push({name: name.trim(), price: price.trim()});
          }
        }
      });
      return items;
    }''')
    return products

products = scrape_with_camoufox('milk')
print(f"Found {len(products)} products")
```

Pros: Undetectable fingerprint spoofing at C++ level, human-like interactions.
Cons: Requires Firefox & Playwright, and may need additional setup on CI or headless environments.

## Legal Considerations

- Respect each platform's robots.txt
- Use data for personal comparison only, not commercial purposes
- Implement rate limiting to avoid overloading platforms
- Review each platform's Terms of Service before use

## Performance

- Complete search should finish in under 15 seconds
- Each platform scrape should finish in under 5 seconds
- Memory usage stays under 500MB during operation