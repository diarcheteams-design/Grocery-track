const { scrapeZepto } = require('./src/scraper/zepto_scraper');
const { scrapeBlinkit } = require('./src/scraper/blinkit_scraper');

// Locate: Mumbai
const location = {
    lat: 19.0760,
    lng: 72.8777,
    city: 'Mumbai',
    pincode: '400069'
};

const query = 'milk';

async function testCore() {
    console.log("=== TESTING CORE PLATFORMS (ZEPTO & BLINKIT) ===");

    // 1. Test Zepto
    console.log("\n1. Testing ZEPTO...");
    try {
        const start = Date.now();
        const zeptoResults = await scrapeZepto(query, location);
        console.log(`[Zepto] Time: ${(Date.now() - start) / 1000}s`);
        console.log(`[Zepto] Found: ${zeptoResults.length} items`);
        if (zeptoResults.length > 0) {
            console.log("Sample Item:", JSON.stringify(zeptoResults[0], null, 2));
        } else {
            console.log("!!! ZEPTO FAILED TO FIND ITEMS !!!");
        }
    } catch (e) {
        console.error("!!! ZEPTO ERROR !!!", e);
    }

    // 2. Test Blinkit
    console.log("\n2. Testing BLINKIT...");
    try {
        const start = Date.now();
        const blinkitResults = await scrapeBlinkit(query, location);
        console.log(`[Blinkit] Time: ${(Date.now() - start) / 1000}s`);
        console.log(`[Blinkit] Found: ${blinkitResults.length} items`);
        if (blinkitResults.length > 0) {
            console.log("Sample Item:", JSON.stringify(blinkitResults[0], null, 2));
        }
    } catch (e) { console.error("!!! BLINKIT ERROR !!!", e); }

    console.log("\n=== TEST COMPLETE ===");
}

testCore();
