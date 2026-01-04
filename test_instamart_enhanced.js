const { scrapeInstamart } = require('./src/scraper/swiggy_scraper');

async function test() {
    console.log("Starting Enhanced Instamart Test...");
    const val = await scrapeInstamart("bread", { lat: 28.4595, lng: 77.0266, pincode: '122001' }); // Gurugram
    console.log(`Found ${val.length} products`);
    if (val.length > 0) console.log(JSON.stringify(val[0], null, 2));
}

test();
