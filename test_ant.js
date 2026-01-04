const { scrapePlatformWithAnt, performProgressiveScrape } = require('./src/scraper/engine');
const { matchProducts } = require('./src/utils/productMatcher');

async function testScrapingAnt() {
    console.log("Testing ScrapingAnt Integration...");

    // Test Single Platform
    console.log("\n1. Testing Single Platform (Blinkit)...");
    const blinkitData = await scrapePlatformWithAnt('blinkit', 'milk');
    console.log(`Blinkit Result count: ${blinkitData.length}`);
    if (blinkitData.length > 0) {
        console.log("Sample Item:", blinkitData[0]);
    } else {
        console.log("WARNING: No data from Blinkit. Setup might be wrong or site changed.");
    }

    // Test Orchestrator
    console.log("\n2. Testing Orchestrator (Progressive)...");
    const allResults = await performProgressiveScrape('milk', { lat: 12.97, lng: 77.59 }, (platform, data) => {
        console.log(`[CB] ${platform} returned ${data.length} items`);
    });

    console.log(`Total items found: ${allResults.flatMap(r => r.data).length}`);

    const matched = matchProducts(allResults.flatMap(r => r.data));
    console.log(`Matched Groups: ${matched.length}`);
}

testScrapingAnt();
