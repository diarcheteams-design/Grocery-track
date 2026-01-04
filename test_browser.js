const { createOptimizedBrowser } = require('./src/scraper/browser');

async function testBrowser() {
    console.log("Testing Optimzed Browser Launch...");
    try {
        const { browser, proxy } = await createOptimizedBrowser();
        console.log("Browser launched successfully!");
        console.log("Browser version:", browser.version());
        console.log("Is Connected:", browser.isConnected());

        await browser.close();
        console.log("Browser closed.");
        console.log("TEST PASSED: Firefox launched with optimized settings.");
    } catch (e) {
        console.error("TEST FAILED:", e);
    }
}

testBrowser();
