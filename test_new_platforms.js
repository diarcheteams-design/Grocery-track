const { scrapeJioMart } = require('./src/scraper/jiomart_scraper');
const { scrapeFlipkartMinutes } = require('./src/scraper/flipkart_minutes_scraper');
const { scrapeDMart } = require('./src/scraper/dmart_scraper');

// Mock Location (Mumbai)
const location = {
    lat: 19.0760,
    lng: 72.8777,
    city: 'Mumbai',
    pincode: '400069'
};

const query = 'milk';

async function test() {
    console.log("=== TESTING NEW PLATFORMS ===");

    console.log("\n1. Testing JioMart...");
    try {
        const jioResults = await scrapeJioMart(query, location);
        console.log(`JioMart Found: ${jioResults.length} items`);
        if (jioResults.length > 0) console.log("Sample:", jioResults[0]);
    } catch (e) { console.error(e); }

    console.log("\n2. Testing Flipkart Minutes...");
    try {
        const flipResults = await scrapeFlipkartMinutes(query, location);
        console.log(`Flipkart Found: ${flipResults.length} items`);
        if (flipResults.length > 0) console.log("Sample:", flipResults[0]);
    } catch (e) { console.error(e); }

    console.log("\n3. Testing DMart...");
    try {
        const dmartResults = await scrapeDMart(query, location);
        console.log(`DMart Found: ${dmartResults.length} items`);
        if (dmartResults.length > 0) console.log("Sample:", dmartResults[0]);
    } catch (e) { console.error(e); }

    console.log("\n=== TEST COMPLETE ===");
}

test();
