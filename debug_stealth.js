const { scrapeWithStealth } = require('./universal_stealth');
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer-extra');
const StealthPlugin = require('puppeteer-extra-plugin-stealth');

(async () => {
    puppeteer.use(StealthPlugin());

    // Launch stealth browser
    const browser = await puppeteer.launch({
        headless: false,
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    try {
        const page = await browser.newPage();
        await page.setViewport({ width: 1280, height: 800 });

        // Instamart Search URL
        const url = 'https://www.swiggy.com/instamart/search?query=milk';

        // Grant permissions
        const context = browser.defaultBrowserContext();
        await context.overridePermissions(url, ['geolocation']);
        await page.setGeolocation({ latitude: 12.9716, longitude: 77.5946 }); // Blr for Instamart test

        console.log('Navigating to ' + url);
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });

        await new Promise(r => setTimeout(r, 10000)); // Wait for render

        const html = await page.content();
        fs.writeFileSync(path.join(__dirname, 'instamart_dump.html'), html);
        console.log('Dumped instamart_dump.html');

        await page.screenshot({ path: path.join(__dirname, 'instamart_dump.png') });

    } catch (e) {
        console.error(e);
    } finally {
        await browser.close();
    }
})();
