const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();
chromium.use(stealth);

/**
 * Blinkit Scraper (Playwright Extra with Stealth)
 * Uses native lat/lng cookies for location.
 */
async function scrapeBlinkit(query, location) {
    let browser;
    try {
        console.log(`[Blinkit] Scraping ${query} for lat: ${location.lat}, lng: ${location.lng} (Stealth Mode)`);

        browser = await chromium.launch({
            headless: true,
            args: [
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security'
            ]
        });

        const context = await browser.newContext({
            viewport: { width: 1280, height: 720 },
            userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
        });

        // Apply native location via cookies
        await context.addCookies([
            { name: 'gr_1_lat', value: location.lat.toString(), domain: '.blinkit.com', path: '/' },
            { name: 'gr_1_lon', value: location.lng.toString(), domain: '.blinkit.com', path: '/' }
        ]);

        const page = await context.newPage();
        const url = `https://blinkit.com/s/?q=${encodeURIComponent(query)}`;

        // More robust navigation
        try {
            await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
        } catch (e) {
            console.log("[Blinkit] Navigation timeout, checking if content loaded anyway...");
        }

        // Wait for ANY product card
        try {
            await page.waitForSelector('div[role="button"][id], a[href*="/prn/"]', { timeout: 15000 });
        } catch (e) {
            console.log("[Blinkit] Selector timeout. Page might be empty or captcha.");
            // Take screenshot for debug if needed
            // await page.screenshot({ path: 'blinkit_debug.png' });
        }

        // Human-like behavior
        await page.waitForTimeout(Math.random() * 2000 + 1000);
        await page.evaluate(() => window.scrollBy(0, 800));
        await page.waitForTimeout(1000);

        const products = await page.evaluate((platform) => {
            const items = [];
            // Try different selectors seen on Blinkit
            const cards = document.querySelectorAll('div[data-test-id="product-card"], div[role="button"][id], a[href*="/prn/"]');

            cards.forEach(card => {
                // Name extraction
                const nameEl = card.querySelector('.tw-line-clamp-2') ||
                    card.querySelector('div[style*="line-clamp: 2"]') ||
                    card.querySelector('div[class*="Product__UpdatedTitle"]');

                // Price extraction
                const priceEl = card.querySelector('.tw-text-200.tw-font-semibold') ||
                    Array.from(card.querySelectorAll('div')).find(el => el.textContent.includes('₹') && el.textContent.length < 10);

                const mrpEl = card.querySelector('.tw-line-through');
                const unitEl = card.querySelector('.tw-text-200.tw-font-medium') ||
                    card.querySelector('div[class*="Product__Subtitle"]');
                const imageEl = card.querySelector('img');

                if (nameEl && priceEl) {
                    const priceText = priceEl.textContent || "";
                    const price = parseFloat(priceText.replace(/[^\d.]/g, '')) || 0;

                    if (price > 0) {
                        items.push({
                            platform: platform,
                            name: nameEl.textContent.trim(),
                            price: price,
                            originalPrice: mrpEl ? parseFloat(mrpEl.textContent.replace(/[^\d.]/g, '')) : price,
                            unit: unitEl ? unitEl.textContent.trim() : "",
                            image: imageEl ? imageEl.src : null,
                            url: card.href || window.location.href,
                            available: true
                        });
                    }
                }
            });
            return items;
        }, 'blinkit');

        await browser.close();

        // Strict Relevance Filtering
        const keywords = query.toLowerCase().split(/\s+/).filter(k => k.length > 2);
        const filteredProducts = products.filter(p => {
            const name = p.name.toLowerCase();
            return keywords.some(k => name.includes(k));
        });

        return filteredProducts.length > 0 ? filteredProducts : products; // Fallback to all if too aggressive

    } catch (error) {
        console.error(`[Blinkit] Error:`, error.message);
        if (browser) try { await browser.close(); } catch (e) { }
        return [];
    }
}

module.exports = { scrapeBlinkit };
