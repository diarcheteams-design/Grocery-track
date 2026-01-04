const { createEnhancedBrowser } = require('./enhanced_browser');

/**
 * Flipkart Minutes (Hyperlocal) Scraper
 * Strategy: HTML First
 * Location: Cookie 'location_pincode'
 */
async function scrapeFlipkartMinutes(query, location) {
    let browserInstance;
    try {
        console.log(`[Flipkart] Scraping ${query} for pincode: ${location.pincode}`);
        const { browser } = await createEnhancedBrowser();
        browserInstance = browser;

        const context = await browser.newContext({
            viewport: { width: 1280, height: 720 },
            userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
        });

        // Apply Location Cookie
        if (location.pincode) {
            await context.addCookies([
                {
                    name: 'location_pincode',
                    value: location.pincode.toString(),
                    domain: '.flipkart.com',
                    path: '/'
                }
            ]);
        }

        const page = await context.newPage();

        // Add Hyperlocal Query Params
        const url = `https://www.flipkart.com/search?q=${encodeURIComponent(query)}&marketplace=HYPERLOCAL&otracker=search&otracker1=search&as-show=on&as=off`;

        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });

        // Wait for grid
        try {
            await page.waitForSelector('div[data-id], div._1AtVbE', { timeout: 10000 });
        } catch (e) { }

        const products = await page.evaluate(() => {
            const items = [];
            // Flipkart's class names are obfuscated and change often. 
            // We rely on structure: div containing price (₹) and name.
            const cards = document.querySelectorAll('div[data-id]');

            cards.forEach(card => {
                const nameEl = card.querySelector('a[title]') || card.querySelector('div._4rR01T') || card.querySelector('.s1Q9rs');
                const priceEl = card.querySelector('div._30jeq3');
                const imgEl = card.querySelector('img._396cs4');
                const linkEl = card.querySelector('a._1fQZEK') || card.querySelector('a.s1Q9rs');
                const unitEl = card.querySelector('div._3D5o0u') || card.querySelector('.f8q8p7'); // Often unit is separate

                if (nameEl && priceEl) {
                    const price = parseFloat(priceEl.innerText.replace(/[^\d.]/g, ''));

                    items.push({
                        platform: 'flipkart_minutes',
                        name: nameEl.innerText || nameEl.title,
                        price: price,
                        originalPrice: price, // Often same
                        unit: unitEl ? unitEl.innerText : "",
                        image: imgEl ? imgEl.src : null,
                        url: linkEl ? linkEl.href : window.location.href,
                        available: true
                    });
                }
            });
            return items;
        });

        await browser.close();
        return products;

    } catch (error) {
        console.error(`[Flipkart] Error:`, error.message);
        if (browserInstance) try { await browserInstance.close(); } catch (e) { }
        return [];
    }
}

module.exports = { scrapeFlipkartMinutes };
