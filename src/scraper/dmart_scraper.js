const { createEnhancedBrowser } = require('./enhanced_browser');

/**
 * DMart Scraper (Experimental)
 * Strategy: HTML Only
 */
async function scrapeDMart(query, location) {
    let browserInstance;
    try {
        console.log(`[DMart] Scraping ${query} (HTML Only)`);
        const { browser } = await createEnhancedBrowser();
        browserInstance = browser;

        const context = await browser.newContext({
            viewport: { width: 1280, height: 720 },
            userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
        });

        const page = await context.newPage();
        const url = `https://www.dmart.in/search?searchTerm=${encodeURIComponent(query)}`;

        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 20000 });

        const products = await page.evaluate(() => {
            const items = [];
            const cards = document.querySelectorAll('.product-item-box, div[class*="product-listing"]');

            cards.forEach(card => {
                const nameEl = card.querySelector('a.product-listing-title') || card.querySelector('.product-title');
                const priceEl = card.querySelector('.product-listing-price') || card.querySelector('.product-price');
                const imgEl = card.querySelector('img');

                if (nameEl && priceEl) {
                    const priceText = priceEl.innerText || "";
                    const price = parseFloat(priceText.replace(/[^\d.]/g, ''));

                    if (price > 0) {
                        items.push({
                            platform: 'dmart',
                            name: nameEl.innerText.trim(),
                            price: price,
                            originalPrice: price,
                            unit: "",
                            image: imgEl ? imgEl.src : null,
                            url: card.querySelector('a') ? card.querySelector('a').href : window.location.href,
                            available: true
                        });
                    }
                }
            });
            return items;
        });

        await browser.close();
        return products;

    } catch (error) {
        console.error(`[DMart] Error:`, error.message);
        if (browserInstance) try { await browserInstance.close(); } catch (e) { }
        return [];
    }
}

module.exports = { scrapeDMart };
