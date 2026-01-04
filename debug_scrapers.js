const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();
chromium.use(stealth);
const path = require('path');

async function debugBB() {
    console.log("Checking BigBasket...");
    const browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({
        viewport: { width: 1280, height: 800 },
        userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
    });
    const page = await context.newPage();
    try {
        await page.goto('https://www.bigbasket.com/ps/?q=milk', { waitUntil: 'domcontentloaded' });
        await page.waitForTimeout(10000);
        await page.screenshot({ path: 'bb_debug.png' });
        console.log("BigBasket screenshot saved.");
    } catch (e) {
        console.error("BB Error:", e.message);
    }
    await browser.close();
}

async function debugSwiggy() {
    console.log("Checking Swiggy...");
    const browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({
        viewport: { width: 1280, height: 800 },
        userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        geolocation: { latitude: 12.9716, longitude: 77.5946 },
        permissions: ['geolocation']
    });
    const page = await context.newPage();
    try {
        await page.goto('https://www.swiggy.com/instamart/search?query=milk', { waitUntil: 'domcontentloaded' });
        await page.waitForTimeout(10000);
        await page.screenshot({ path: 'swiggy_debug.png' });
        console.log("Swiggy screenshot saved.");
    } catch (e) {
        console.error("Swiggy Error:", e.message);
    }
    await browser.close();
}

(async () => {
    await debugBB();
    await debugSwiggy();
})();
