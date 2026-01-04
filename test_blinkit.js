const { scrapeBlinkit } = require('./src/scraper/blinkit_scraper');

async function test() {
    console.log("Starting Blinkit Scraper Test...");
    const val = await scrapeBlinkit("chips", { lat: 12.9716, lng: 77.5946 }); // Bangalore coordinates
    console.log("Scraper Result:", JSON.stringify(val, null, 2));
}

test();
