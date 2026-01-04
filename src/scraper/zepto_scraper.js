const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();
chromium.use(stealth);

/**
 * Zepto Scraper (Playwright Extra with Stealth)
 * Uses advanced evasion and hybrid extraction.
 */
async function scrapeZepto(query, location) {
    let browser;
    try {
        const city = location.city || 'Gurugram';
        console.log(`[Zepto] Scraping ${query} for city: ${city} (Stealth Mode)`);

        browser = await chromium.launch({
            headless: true, // Primary: true, Fallback for debug: false
            args: [
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process'
            ]
        });

        const context = await browser.newContext({
            viewport: { width: 375, height: 812 },
            userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1',
            isMobile: true,
            hasTouch: true
        });

        // Apply Location via Session Headers
        await context.setExtraHTTPHeaders({
            'x-user-latitude': location.lat.toString(),
            'x-user-longitude': location.lng.toString(),
            'x-user-city': city
        });

        const page = await context.newPage();

        // Track network responses
        const networkProducts = [];
        page.on('response', async response => {
            const url = response.url();
            if (url.includes('/api/v1/search/') || url.includes('/inventory/catalog')) {
                try {
                    const data = await response.json();
                    const searchResults = data?.data?.searchResults || data?.products || [];
                    searchResults.forEach(res => {
                        const product = res.product || res;
                        if (product.name && product.id) {
                            networkProducts.push({
                                platform: 'zepto',
                                name: product.name,
                                price: (product.sellingPrice || product.price) / 100 || 0,
                                originalPrice: (product.mrp || product.price) / 100 || 0,
                                unit: product.weight || product.packSizeBytes || product.quantity || "", // Prioritize weight/size (e.g. 500g) over "1 pack"
                                image: product.image || (product.images?.[0]?.url),
                                url: `https://www.zepto.com/pn/${product.slug || product.id}`,
                                available: true
                            });
                        }
                    });
                } catch (e) { }
            }
        });

        const searchUrl = `https://www.zeptonow.com/search?query=${encodeURIComponent(query)}`;
        // Hardened: use domcontentloaded + fixed wait instead of networkidle which flakes on Zepto's live updates
        try {
            await page.goto(searchUrl, { waitUntil: 'domcontentloaded', timeout: 30000 });
            await page.waitForTimeout(5000); // Give 5s for JS to hydrate products
        } catch (navErr) {
            console.warn(`[Zepto] Navigation warning: ${navErr.message}`);
        }

        // Human-like delays and interaction
        await page.waitForTimeout(Math.random() * 2000 + 1000);
        await page.mouse.move(Math.random() * 100, Math.random() * 100);
        await page.evaluate(() => window.scrollBy(0, 400));
        await page.waitForTimeout(1000);

        // EXTRACTION OPTION 1: DOM
        let domProducts = await page.evaluate((platform) => {
            const items = [];
            const cards = Array.from(document.querySelectorAll('a[href*="/pn/"], a[href*="/pvid/"]'));

            cards.forEach(card => {
                const text = card.innerText;
                const lines = text.split('\n').map(l => l.trim()).filter(l => l);
                let price = 0, originalPrice = 0, name = "", unit = "";

                const priceLineIndex = lines.findIndex(l => l.startsWith('₹'));
                if (priceLineIndex !== -1) {
                    price = parseFloat(lines[priceLineIndex].replace(/[^\d.]/g, '')) || 0;
                    let nextIndex = priceLineIndex + 1;
                    if (lines[nextIndex] && lines[nextIndex].startsWith('₹')) {
                        originalPrice = parseFloat(lines[nextIndex].replace(/[^\d.]/g, '')) || price;
                        nextIndex++;
                    } else { originalPrice = price; }

                    // Improved name extraction: 
                    // Skip lines that are just numbers, discount badges (₹/OFF), or very short
                    while (lines[nextIndex] && (
                        lines[nextIndex].includes('OFF') ||
                        lines[nextIndex].startsWith('₹') ||
                        lines[nextIndex].length < 2 ||
                        /^\d+$/.test(lines[nextIndex])
                    )) {
                        nextIndex++;
                    }

                    name = lines[nextIndex] || "";

                    // Look for unit in subsequent lines. It usually looks like "500 g" or "1 kg"
                    let unitLine = lines[nextIndex + 1] || "";
                    if (unitLine.toLowerCase().includes('pack') && lines[nextIndex + 2]) {
                        if (/\d+\s*(ml|l|g|kg)/i.test(lines[nextIndex + 2])) {
                            unitLine = lines[nextIndex + 2];
                        }
                    }
                    unit = unitLine;
                }

                // Final validation of name - if it's still junk, avoid it
                if (name && !name.startsWith('₹') && name.length > 2 && price > 0) {
                    // Refine unit
                    if (unit.toLowerCase().includes('pack') && unit.includes('(') && unit.includes(')')) {
                        const match = unit.match(/\((.*?)\)/);
                        if (match && match[1]) unit = match[1];
                    }
                    if (unit.trim().toLowerCase() === '1 unit' || unit.trim().toLowerCase() === '1 pack') {
                        const nameMatch = name.match(/(\d+\s*(?:ml|l|g|kg))/i);
                        if (nameMatch) unit = nameMatch[0];
                    }

                    const imageEl = card.querySelector('img');
                    items.push({
                        platform,
                        name: name,
                        price: price,
                        originalPrice: originalPrice,
                        unit: unit,
                        image: imageEl?.src || null,
                        url: card.href,
                        available: true
                    });
                }
            });
            return items;
        }, 'zepto');

        // HYBRID MERGE: Prioritize Network Products (usually cleaner), 
        // then add DOM products that aren't already captured.
        let products = [...networkProducts];

        domProducts.forEach(domItem => {
            const alreadyExists = products.some(p =>
                p.name.toLowerCase() === domItem.name.toLowerCase() ||
                (p.url && domItem.url && p.url.split('?')[0] === domItem.url.split('?')[0])
            );
            if (!alreadyExists) {
                products.push(domItem);
            }
        });

        if (products.length === 0) {
            console.log('[Zepto] No valid products found in DOM or Network.');
        }

        await browser.close();

        // Final deduplication and filtering of bad names
        const allProducts = products
            .filter(item => item.name && item.name.length > 2 && !item.name.startsWith('₹'))
            .filter((item, index, self) =>
                index === self.findIndex((t) => t.name === item.name && t.price === item.price)
            );

        // Strict Relevance Filtering
        const keywords = query.toLowerCase().split(/\s+/).filter(k => k.length > 2);
        const filteredProducts = allProducts.filter(p => {
            const name = p.name.toLowerCase();
            return keywords.some(k => name.includes(k));
        });

        return filteredProducts.length > 0 ? filteredProducts : allProducts;

    } catch (error) {
        console.error(`[Zepto] Error:`, error.message);
        if (browser) try { await browser.close(); } catch (e) { }
        return [];
    }
}

module.exports = { scrapeZepto };
