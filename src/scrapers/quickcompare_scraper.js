
const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();
chromium.use(stealth);
const axios = require('axios');

/**
 * URL Builder for QuickCompare
 */
function buildQuickCompareURL(query, location = {}) {
    const baseURL = 'https://quickcompare.in/';
    const params = new URLSearchParams({
        'q': query
    });

    if (location.city) {
        params.append('location', location.city);
    } else if (location.address) {
        // Try to extract city or just use address
        params.append('location', location.address);
    }

    if (location.lat && location.lng) {
        params.append('lat', location.lat.toString());
        params.append('lng', location.lng.toString());
    }

    return `${baseURL}?${params.toString()}`;
}

/**
 * Rate Limiting Config
 */
const rateLimits = {
    requestsPerMinute: 10,
    delayBetweenRequests: 6000,
    maxConcurrentRequests: 1
};

const requestTracker = {
    lastRequestTime: 0,
    requestCount: 0,
    resetTime: Date.now() + 60000
};

async function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function enforceRateLimit() {
    const now = Date.now();
    if (now > requestTracker.resetTime) {
        requestTracker.requestCount = 0;
        requestTracker.resetTime = now + 60000;
    }

    if (requestTracker.requestCount >= rateLimits.requestsPerMinute) {
        const waitTime = requestTracker.resetTime - now;
        console.log(`[QC Scraper] Rate limit reached. Waiting ${waitTime}ms...`);
        await sleep(waitTime);
        requestTracker.resetTime = Date.now() + 60000;
        requestTracker.requestCount = 0;
    }

    const timeSinceLastRequest = now - requestTracker.lastRequestTime;
    if (timeSinceLastRequest < rateLimits.delayBetweenRequests) {
        const delayNeeded = rateLimits.delayBetweenRequests - timeSinceLastRequest;
        console.log(`[QC Scraper] Polite delay: waiting ${delayNeeded}ms...`);
        await sleep(delayNeeded);
    }

    requestTracker.lastRequestTime = Date.now();
    requestTracker.requestCount++;
}

/**
 * Main Scraper Function
 */
async function scrapeQuickCompare(query, location) {
    await enforceRateLimit();

    console.log(`[QC Scraper] Starting search for "${query}"...`);

    // Check availability first as per ethical config
    const isUp = await checkQuickCompareAvailability();
    if (!isUp) {
        return { success: false, error: 'QuickCompare unavailable' };
    }

    const browser = await chromium.launch({
        headless: true,
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    try {
        const context = await browser.newContext({
            userAgent: 'QuickCompareBot/1.0 (Fallback scraper; pair-programming experiment; ethical-intent)',
            viewport: { width: 1280, height: 1000 },
            locale: 'en-IN',
            timezoneId: 'Asia/Kolkata'
        });

        const page = await context.newPage();
        const url = buildQuickCompareURL(query, location);

        await page.goto(url, {
            waitUntil: 'domcontentloaded',
            timeout: 60000
        });

        // Wait for the "Okay" button if it appears
        try {
            const okayButton = await page.$('button:has-text("Okay")');
            if (okayButton) {
                await okayButton.click();
            }
        } catch (e) { }

        // Sometimes search doesn't trigger automatically
        await page.waitForTimeout(2000);
        const input = await page.$('input[placeholder*="search" i]');
        if (input) {
            await input.focus();
            await page.keyboard.press('Enter');
        }

        // Wait for results
        console.log(`[QC Scraper] Waiting for results on ${url}...`);
        // The results are in cards
        await page.waitForSelector('div.flex.grow.flex-col', { timeout: 20000 }).catch(() => { });

        // Give it more time to load prices via JS
        await page.waitForTimeout(5000);

        const products = await page.evaluate(() => {
            // Target the card container
            const cards = Array.from(document.querySelectorAll('div.flex.flex-col.gap-2.rounded-md'));

            return cards.map(card => {
                const nameEl = card.querySelector('div.line-clamp-2');
                const brandEl = card.querySelector('div.line-clamp-1');
                const name = nameEl ? nameEl.textContent.trim() : '';
                const brand = brandEl ? brandEl.textContent.trim() : '';

                // Image is in the first child div.relative
                const imgEl = card.querySelector('img.object-contain');
                const image = imgEl ? imgEl.src : '';

                const platformRows = Array.from(card.querySelectorAll('div.rounded-xl, div.rounded-md'));
                const prices = {};

                platformRows.forEach(row => {
                    const img = row.querySelector('img');
                    const platformAlt = img ? (img.alt || img.src).toLowerCase() : '';
                    if (!platformAlt) return;

                    const priceEl = row.querySelector('span.text-m.font-bold, span[class*="font-bold"]');
                    if (!priceEl) return;

                    const priceText = priceEl.textContent.trim();
                    const price = parseFloat(priceText.replace(/[^0-9.]/g, ''));

                    if (price) {
                        if (platformAlt.includes('blinkit')) prices['blinkit'] = price;
                        else if (platformAlt.includes('zepto')) prices['zepto'] = price;
                        else if (platformAlt.includes('instamart') || platformAlt.includes('swiggy')) prices['instamart'] = price;
                        else if (platformAlt.includes('bigbasket') || platformAlt.includes('bbnow')) prices['bigbasket'] = price;
                        else if (platformAlt.includes('minutes')) prices['flipkart_minutes'] = price;
                        else if (platformAlt.includes('jiomart')) prices['jiomart'] = price;
                        else if (platformAlt.includes('dmart')) prices['dmart'] = price;
                    }
                });

                return {
                    name: brand ? `${brand} ${name}` : name,
                    image,
                    prices
                };
            }).filter(p => p.name && Object.keys(p.prices).length > 0);
        });

        console.log(`[QC Scraper] Successfully extracted ${products.length} products`);
        return {
            success: true,
            source: 'quickcompare',
            data: products
        };

    } catch (err) {
        console.error(`[QC Scraper] Error: ${err.message}`);
        return { success: false, error: err.message };
    } finally {
        await browser.close();
    }
}

async function checkQuickCompareAvailability() {
    try {
        const response = await axios.get('https://quickcompare.in/', {
            timeout: 5000,
            headers: { 'User-Agent': 'QuickCompareBot/1.0 (Health check)' }
        });
        return response.status === 200;
    } catch (e) {
        return false;
    }
}

module.exports = { scrapeQuickCompare };
