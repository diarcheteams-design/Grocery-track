const BigBasketScraper = require('./src/scrapers/bigbasket');
const InstamartScraper = require('./src/scrapers/instamart');

async function testIntegration() {
    console.log("Testing BigBasket Integration...");
    const bb = new BigBasketScraper();
    const bbResults = await bb.scrape("milk");
    console.log("BigBasket Results:", bbResults.length);
    if (bbResults.length > 0) {
        console.log("Sample:", bbResults[0]);
    } else {
        console.log("BigBasket failed to find products.");
    }

    console.log("\nTesting Instamart Integration...");
    const im = new InstamartScraper();
    const imResults = await im.scrape("milk");
    console.log("Instamart Results:", imResults.length);
    if (imResults.length > 0) {
        console.log("Sample:", imResults[0]);
    } else {
        console.log("Instamart failed to find products.");
    }
}

testIntegration();
