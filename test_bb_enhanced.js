const { scrapeBigBasket } = require('./src/scraper/bb_scraper');

async function test() {
    console.log("Starting Enhanced BigBasket Test...");
    const val = await scrapeBigBasket("bread", { lat: 28.4595, lng: 77.0266, city: 'Gurugram' }); // Gurugram
    console.log(`Found ${val.length} products`);
    if (val.length > 0) console.log(JSON.stringify(val[0], null, 2));
}

test();
