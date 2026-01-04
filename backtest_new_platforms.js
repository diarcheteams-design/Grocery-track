const { scrapeJioMart } = require('./src/scraper/jiomart_scraper');
const { scrapeFlipkartMinutes } = require('./src/scraper/flipkart_minutes_scraper');
const { scrapeDMart } = require('./src/scraper/dmart_scraper');

// Locate: Mumbai
const location = {
    lat: 19.0760,
    lng: 72.8777,
    city: 'Mumbai',
    pincode: '400069'
};

const query = 'milk';

async function testV2() {
    console.log("=== BACKTESTING NEW PLATFORMS (HEADLESS: TRUE) ===");
    // Note: To really see browser, we would need to edit scraper files to be headless: false temporarily.
    // But we check if logic works at all first.

    console.log("\n1. Testing JioMart...");
    try {
        const jioResults = await scrapeJioMart(query, location);
        console.log(`JioMart Found: ${jioResults.length} items`);
    } catch (e) { console.error(e); }

    console.log("\n2. Testing Flipkart Minutes...");
    try {
        const flipResults = await scrapeFlipkartMinutes(query, location);
        console.log(`Flipkart Found: ${flipResults.length} items`);
    } catch (e) { console.error(e); }

    console.log("\n3. Testing DMart...");
    try {
        const dmartResults = await scrapeDMart(query, location);
        console.log(`DMart Found: ${dmartResults.length} items`);
    } catch (e) { console.error(e); }

    console.log("\n=== TEST COMPLETE ===");
}

testV2();
