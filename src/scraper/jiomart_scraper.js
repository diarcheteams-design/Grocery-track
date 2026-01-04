const { createEnhancedBrowser } = require('./enhanced_browser');

/**
 * JioMart Scraper
 * Strategy: HTML DOM -> Network Fallback
 * Location: Cookie 'JIO_MART_CITY'
 */
async function scrapeJioMart(query, location) {
    let browserInstance;
    try {
        console.log(`[JioMart] Scraping ${query} for city: ${location.city}`);
        const { browser } = await createEnhancedBrowser();
        browserInstance = browser;

        const context = await browser.newContext({
            viewport: { width: 1280, height: 720 },
            userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
        });

        // Apply Location Cookie
        if (location.city) {
            await context.addCookies([
                {
                    name: 'JIO_MART_CITY',
                    value: location.city,
                    domain: '.jiomart.com',
                    path: '/'
                }
            ]);
        }

        const page = await context.newPage();

        // Network listener for fallback
        const networkProducts = [];
        page.on('response', async response => {
            const url = response.url();
            if (url.includes('algolia.net') || url.includes('/api/v1/search')) {
                try {
                    const data = await response.json();
                    const hits = data.hits || data.results?.[0]?.hits || [];
                    hits.forEach(hit => {
                        if (hit.name || hit.display_name) {
                            networkProducts.push({
                                platform: 'jiomart',
                                name: hit.display_name || hit.name,
                                price: parseFloat(hit.selling_price || hit.price),
                                originalPrice: parseFloat(hit.mrp || hit.price),
                                unit: hit.weight || "",
                                image: hit.image_url || `https://www.jiomart.com/${hit.image_path}`,
                                url: `https://www.jiomart.com/${hit.url || hit.slug}`,
                                available: true
                            });
                        }
                    });
                } catch (e) { }
            }
        });

        const url = `https://www.jiomart.com/search?q=${encodeURIComponent(query)}`;
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });

        // DOM Extraction
        let products = await page.evaluate(() => {
            const items = [];
            const cards = document.querySelectorAll('.plp-card-container, .ais-InfiniteHits-item');

            cards.forEach(card => {
                const nameEl = card.querySelector('.plp-card-details-name') || card.querySelector('.cls-get-name');
                const priceEl = card.querySelector('.plp-card-details-price') || card.querySelector('.cls-get-price');
                const originalPriceEl = card.querySelector('.plp-card-details-price-mrp .strike') || card.querySelector('.strike');
                const imgEl = card.querySelector('img');
                const linkEl = card.querySelector('a');

                if (nameEl && priceEl) {
                    const priceText = priceEl.innerText || "";
                    const price = parseFloat(priceText.replace(/[^\d.]/g, ''));

                    if (price > 0) {
                        items.push({
                            platform: 'jiomart',
                            name: nameEl.innerText.trim(),
                            price: price,
                            originalPrice: originalPriceEl ? parseFloat(originalPriceEl.innerText.replace(/[^\d.]/g, '')) : price,
                            unit: "", // Hard to find reliable unit in grid
                            image: imgEl ? imgEl.src : null,
                            url: linkEl ? linkEl.href : window.location.href,
                            available: true
                        });
                    }
                }
            });
            return items;
        });

        // Fallback
        if (products.length === 0 && networkProducts.length > 0) {
            console.log(`[JioMart] DOM empty, using ${networkProducts.length} network items.`);
            products = networkProducts;
        }

        await browser.close();
        return products;

    } catch (error) {
        console.error(`[JioMart] Error:`, error.message);
        if (browserInstance) try { await browserInstance.close(); } catch (e) { }
        return [];
    }
}

module.exports = { scrapeJioMart };
