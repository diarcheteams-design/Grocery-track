const { scrapeBigBasket } = require('./src/scraper/bb_scraper');
const { scrapeInstamart } = require('./src/scraper/swiggy_scraper');

async function test() {
    const location = { lat: 28.4595, lng: 77.0266 }; // Gurugram
    try {
        console.log("Testing BigBasket...");
        const bb = await scrapeBigBasket("milk", location);
        console.log(`BigBasket found ${bb.length} items`);
        if (bb.length > 0) {
            console.log("First BB item:", bb[0].name, "₹" + bb[0].price);
        } else {
            console.log("❌ BigBasket returned no results.");
        }

        console.log("\nTesting Instamart...");
        const im = await scrapeInstamart("milk", location);
        console.log(`Instamart found ${im.length} items`);
        if (im.length > 0) {
            console.log("First IM item:", im[0].name, "₹" + im[0].price);
        } else {
            console.log("❌ Instamart returned no results.");
        }
    } catch (e) {
        console.error("Test failed:", e);
    }
}

test();
