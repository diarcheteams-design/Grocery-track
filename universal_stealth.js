const puppeteer = require('puppeteer-extra');
const StealthPlugin = require('puppeteer-extra-plugin-stealth');

puppeteer.use(StealthPlugin());

/**
 * Universal Stealth Scraper
 * Uses heuristics (Image + nearby Price) to extract products from any QC site.
 */
async function scrapeWithStealth(platform, url) {
    const browser = await puppeteer.launch({
        headless: true, // Use headless=true for production, false if debugging needed
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-accelerated-2d-canvas',
            '--disable-gpu'
        ]
    });

    try {
        const page = await browser.newPage();

        // Emulate Mobile for Instamart (Bypass Desktop Blocks)
        if (platform === 'instamart') {
            const iPhone = puppeteer.devices['iPhone 12 Pro'];
            await page.emulate(iPhone);
        } else {
            await page.setViewport({ width: 1280, height: 800 });
        }

        // 1. Geolocation Injection (Critical for QC apps)
        const context = browser.defaultBrowserContext();
        try {
            await context.overridePermissions(url, ['geolocation']);
            // Gurugram coordinates (or pass from arg)
            await page.setGeolocation({ latitude: 28.4652, longitude: 77.0616 });
        } catch (e) {
            console.warn(`[Stealth] Geolocation perm failed: ${e.message}`);
        }

        console.log(`[Stealth] Navigating to ${url}`);
        await page.goto(url, { waitUntil: 'networkidle2', timeout: 60000 });

        // Wait for hydration
        await new Promise(r => setTimeout(r, 5000));

        // 2. Heuristic Extraction
        const products = await page.evaluate((platform) => {
            const results = [];
            const seenNames = new Set();

            // Helper: Find text matching price regex in element or children
            const getPrice = (el) => {
                const text = el.innerText || '';
                const match = text.match(/₹\s*([\d,]+)/);
                return match ? parseFloat(match[1].replace(/,/g, '')) : null;
            };

            // Strategy: Find all images, look for nearby price
            const images = document.querySelectorAll('img');

            images.forEach(img => {
                const name = img.alt;
                const src = img.src;

                // Filter invalid images
                if (!name || name.length < 3 || name.toLowerCase().includes('logo')) return;
                if (src.includes('svg') || src.includes('icon')) return;

                // Traverse Up to find a container that has a price
                let current = img.parentElement;
                let price = null;
                let steps = 0;

                while (current && steps < 5) {
                    // Check if this container has a price
                    price = getPrice(current);
                    if (price) break;
                    current = current.parentElement;
                    steps++;
                }

                if (price && current) {
                    // We found a product card!
                    // Try to find weight/unit? (regex for g/kg/ml/L)
                    const text = current.innerText;
                    const unitMatch = text.match(/(\d+\s*(?:g|kg|ml|l|pcs))/i);
                    const unit = unitMatch ? unitMatch[0] : '';

                    // Sanity check price
                    if (price > 10 && !seenNames.has(name)) {
                        seenNames.add(name);
                        results.push({
                            platform: platform,
                            name: name,
                            image: src,
                            price: price,
                            originalPrice: price, // Fallback
                            unit: unit,
                            source: 'stealth-heuristic'
                        });
                    }
                }
            });

            return results;
        }, platform);

        console.log(`[Stealth] Extracted ${products.length} products`);
        return products;

    } catch (error) {
        console.error(`[Stealth] Error: ${error.message}`);
        return [];
    } finally {
        await browser.close();
    }
}

module.exports = { scrapeWithStealth };
