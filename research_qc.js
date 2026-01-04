
const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();
chromium.use(stealth);

(async () => {
    const browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({
        userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        viewport: { width: 1280, height: 1000 }
    });
    const page = await context.newPage();

    console.log("Navigating to QuickCompare...");
    try {
        await page.goto('https://quickcompare.in/?q=milk&location=Bangalore', {
            waitUntil: 'domcontentloaded',
            timeout: 60000
        });

        console.log("Waiting for popup...");
        await page.waitForTimeout(3000);

        // Try to click "Okay" if it exists
        try {
            const okayButton = await page.$('button:has-text("Okay")');
            if (okayButton) {
                console.log("Clicking Okay button...");
                await okayButton.click();
            }
        } catch (e) { }

        console.log("Triggering search by pressing Enter on input...");
        const input = await page.$('input[placeholder*="search" i], input[value="milk"]');
        if (input) {
            await input.focus();
            await page.keyboard.press('Enter');
        }

        console.log("Waiting for results (15s)...");
        await page.waitForTimeout(15000);

        const content = await page.content();
        const fs = require('fs');
        fs.writeFileSync('quickcompare_dump_v2.html', content);

        await page.screenshot({ path: 'quickcompare_screenshot_v2.png', fullPage: true });
        console.log("Dumped HTML to quickcompare_dump_v2.html and screenshot to quickcompare_screenshot_v2.png");

    } catch (err) {
        console.error("Error:", err.message);
    } finally {
        await browser.close();
    }
})();
