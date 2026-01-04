const { chromium } = require('playwright-extra');
const StealthPlugin = require('puppeteer-extra-plugin-stealth');
const AnonUA = require('puppeteer-extra-plugin-anonymize-ua');
const Tesseract = require('tesseract.js');
const sharp = require('sharp');
const fs = require('fs');

// Register plugins
chromium.use(StealthPlugin());
chromium.use(AnonUA());

// ============================================================================
// CONFIGURATION & UTILS
// ============================================================================

function getRandomProxy() {
    // Placeholder: Return undefined for direct connection or implement proxy logic here
    const proxies = [
        // 'http://user:pass@host:port',
    ];
    return proxies.length > 0 ? proxies[Math.floor(Math.random() * proxies.length)] : undefined;
}

async function createStealthBrowser() {
    const proxy = getRandomProxy();
    const browser = await chromium.launch({
        headless: true,
        proxy: proxy ? { server: proxy } : undefined,
        args: [
            '--disable-blink-features=AutomationControlled',
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-gpu',
            '--window-size=1920,1080',
        ]
    });

    return { browser, proxy };
}

async function createStealthContext(browser, location) {
    const context = await browser.newContext({
        geolocation: {
            latitude: location.lat,
            longitude: location.lng
        },
        permissions: ['geolocation'],
        userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        viewport: { width: 1920, height: 1080 },
        deviceScaleFactor: 1,
        isMobile: false,
        hasTouch: false,
        locale: 'en-IN',
        timezoneId: 'Asia/Kolkata',
        extraHTTPHeaders: {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-IN,en-US;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1'
        }
    });
    return context;
}

async function injectStealthScripts(page) {
    await page.addInitScript(() => {
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
        Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en', 'en-IN'] });

        // WebGL spoofing
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function (parameter) {
            if (parameter === 37445) return 'Intel Inc.';
            if (parameter === 37446) return 'Intel Iris OpenGL Engine';
            return getParameter.call(this, parameter);
        };

        // Canvas fingerprint randomization
        const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
        HTMLCanvasElement.prototype.toDataURL = function (type) {
            if (type === 'image/png') {
                const context = this.getContext('2d');
                const shift = Math.floor(Math.random() * 10) - 5;
                const imageData = context.getImageData(0, 0, this.width, this.height);
                for (let i = 0; i < imageData.data.length; i += 4) {
                    imageData.data[i] = Math.min(255, Math.max(0, imageData.data[i] + shift));
                }
                context.putImageData(imageData, 0, 0);
            }
            return originalToDataURL.apply(this, arguments);
        };

        window.chrome = { runtime: {} };

        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications'
                ? Promise.resolve({ state: 'denied' })
                : originalQuery(parameters)
        );
    });
}

function estimatePincode(lat, lng) {
    const locations = {
        'bangalore': { latMin: 12.85, latMax: 13.10, lngMin: 77.45, lngMax: 77.75, pincode: '560001' },
        'mumbai': { latMin: 18.90, latMax: 19.30, lngMin: 72.70, lngMax: 73.00, pincode: '400001' },
        'delhi': { latMin: 28.40, latMax: 28.75, lngMin: 77.00, lngMax: 77.40, pincode: '110001' },
        'hyderabad': { latMin: 17.30, latMax: 17.55, lngMin: 78.35, lngMax: 78.60, pincode: '500001' },
        'chennai': { latMin: 12.95, latMax: 13.15, lngMin: 80.15, lngMax: 80.30, pincode: '600001' }
    };

    for (const [city, bounds] of Object.entries(locations)) {
        if (lat >= bounds.latMin && lat <= bounds.latMax &&
            lng >= bounds.lngMin && lng <= bounds.lngMax) {
            return bounds.pincode;
        }
    }
    return '560001'; // Default Bangalore
}

async function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// ============================================================================
// OCR ENGINE
// ============================================================================

async function preprocessForOCR(screenshot) {
    return await sharp(screenshot)
        .resize(null, 150, {
            kernel: sharp.kernel.lanczos3,
            fit: 'contain'
        })
        .greyscale()
        .normalize()
        .sharpen()
        .threshold(128)
        .extend({
            top: 10,
            bottom: 10,
            left: 10,
            right: 10,
            background: { r: 255, g: 255, b: 255 }
        })
        .toBuffer();
}

async function extractPriceFromScreenshot(screenshot) {
    try {
        const processedImage = await preprocessForOCR(screenshot);

        const { data: { text, confidence } } = await Tesseract.recognize(
            processedImage,
            'eng',
            {
                tessedit_char_whitelist: '0123456789₹.Rs',
                tessedit_pageseg_mode: Tesseract.PSM.SINGLE_LINE,
                tessedit_ocr_engine_mode: Tesseract.OEM.LSTM_ONLY
            }
        );

        const priceMatch = text.match(/(\d+(?:\.\d{1,2})?)/);

        if (priceMatch) {
            const price = parseFloat(priceMatch[1]);
            // Basic validation: price should be reasonable
            if (price >= 1 && price <= 20000) {
                return {
                    price: price,
                    confidence: confidence,
                    rawText: text
                };
            }
        }
        return null;
    } catch (e) {
        // console.error("OCR Error:", e);
        return null;
    }
}

function extractNumber(text) {
    if (!text) return null;
    const match = text.match(/(\d+(?:\.\d{1,2})?)/);
    return match ? parseFloat(match[1]) : null;
}

// ============================================================================
// BIGBASKET SCRAPER
// ============================================================================

async function handleBigBasketLocationSetup(page, location) {
    try {
        const locationButton = await page.$('button[class*="location"], a[href*="change-location"]', { timeout: 3000 });
        if (locationButton) {
            await locationButton.click();
            await page.waitForTimeout(1500);

            const pincodeInput = await page.$('input[placeholder*="pincode"], input[name="pincode"]');
            if (pincodeInput) {
                const pincode = estimatePincode(location.lat, location.lng);
                await pincodeInput.fill(pincode);
                await page.keyboard.press('Enter');
                await page.waitForTimeout(2000);
            }
        }
    } catch (e) {
        // console.log("No location popup found or already set");
    }
}

async function waitForCloudflarePass(page) {
    try {
        const selectors = [
            'iframe[src*="challenges.cloudflare"]',
            'div#cf-wrapper',
            'div.cf-browser-verification'
        ];

        let challengeFound = false;
        for (const selector of selectors) {
            if (await page.$(selector)) {
                challengeFound = true;
                break;
            }
        }

        if (challengeFound) {
            console.log("[BigBasket] Cloudflare challenge detected - waiting for auto-solve...");
            try {
                await page.waitForFunction(() => {
                    const selectors = [
                        'iframe[src*="challenges.cloudflare"]',
                        'div#cf-wrapper',
                        'div.cf-browser-verification'
                    ];
                    return !selectors.some(sel => document.querySelector(sel));
                }, { timeout: 20000 });
                console.log("[BigBasket] Cloudflare passed!");
                await page.waitForTimeout(3000);
            } catch (timeout) {
                console.log("[BigBasket] Cloudflare challenge timeout");
                // Don't throw immediately, maybe we can scrape anyway?
            }
        }
    } catch (e) { }
}

async function captureBigBasketPrices(page) {
    try {
        await page.waitForSelector('div[class*="product"], div[class*="SKUDeck"]', { timeout: 10000 });
    } catch (e) {
        return [];
    }

    await page.waitForTimeout(2000);

    // Generic selectors for BigBasket products
    // Note: Selectors might need tuning based on live site changes.
    const productCards = await page.$$('div[class*="Product___StyledDiv"], div[class*="SKUDeck___StyledDiv"], li[class*="PaginateItems___StyledLi"]');

    const products = [];

    for (const card of productCards) {
        try {
            const nameElement = await card.$('a[class*="Title___StyledLink"], div[class*="product-name"], h3');
            const productName = await nameElement?.textContent();

            if (!productName) continue;

            // Try DOM Extraction first
            const priceElement = await card.$('span[class*="Pricing___StyledLabel"], span[class*="selling-price"], span[class*="discnt-price"]');
            let price = 0;
            let method = 'DOM';
            let confidence = 100;

            if (priceElement) {
                const priceText = await priceElement.textContent();
                price = extractNumber(priceText);
            }

            // OCR Fallback if price is missing or suspicious
            if (!price) {
                // If we have a price element but couldn't parse text, or logic requires OCR
                // Sometimes price is hidden in canvas or obscure element.
                // Let's assume there is *some* element that represents price area.
                // If we can't find specific price element, maybe screenshot the bottom half of the card?

                const ocrTarget = priceElement || card; // Fallback to card if no price element

                if (ocrTarget) {
                    // console.log(`[BigBasket] OCR scanning for: ${productName.trim().substring(0, 20)}...`);
                    const screenshot = await ocrTarget.screenshot({ type: 'png' });
                    const ocrResult = await extractPriceFromScreenshot(screenshot);

                    if (ocrResult && ocrResult.price) {
                        price = ocrResult.price;
                        confidence = ocrResult.confidence;
                        method = 'OCR';
                    }
                }
            }

            if (price) {
                const imgElement = await card.$('img');
                const image = imgElement ? await imgElement.getAttribute('src') : '';

                products.push({
                    name: productName.trim(),
                    price: price,
                    image: image,
                    confidence: confidence,
                    method: method,
                    platform: 'bigbasket'
                });
            }

        } catch (error) {
            //   console.log(`Failed to extract product: ${error}`);
            continue;
        }
    }

    return products;
}

async function scrapeBigBasket(query, location) {
    console.log("[BigBasket] Starting DOM scrape...");
    const { browser, proxy } = await createStealthBrowser();

    try {
        const context = await createStealthContext(browser, location);
        const page = await context.newPage();
        await injectStealthScripts(page);

        // Visit homepage
        await page.goto('https://www.bigbasket.com/', { waitUntil: 'domcontentloaded', timeout: 30000 });
        await page.waitForTimeout(3000);

        // Handle location
        await handleBigBasketLocationSetup(page, location);

        // Search
        const searchUrl = `https://www.bigbasket.com/ps/?q=${encodeURIComponent(query)}`;
        await page.goto(searchUrl, { waitUntil: 'domcontentloaded', timeout: 30000 });
        await page.waitForTimeout(2000);

        await waitForCloudflarePass(page);

        // Scroll
        await page.evaluate('window.scrollBy(0, 400)');
        await page.waitForTimeout(1500);

        const products = await captureBigBasketPrices(page);

        return {
            success: true,
            platform: 'bigbasket',
            data: products,
            method: products.some(p => p.method === 'OCR') ? 'Mixed (OCR+DOM)' : 'DOM'
        };

    } catch (error) {
        console.log(`[BigBasket] Error: ${error.message}`);
        try {
            await page.screenshot({ path: 'bigbasket_error.png', fullPage: true });
        } catch (e) { }
        return {
            success: false,
            platform: 'bigbasket',
            data: [],
            error: error.message
        };
    } finally {
        await browser.close();
    }
}

// ============================================================================
// INSTAMART SCRAPER
// ============================================================================

async function handleInstamartLocationSetup(page) {
    try {
        const detectButton = await page.$('button[class*="detect"], button[class*="location"]', { timeout: 3000 });
        if (detectButton) {
            await detectButton.click();
            await page.waitForTimeout(2500);
        }

        const locationModal = await page.$('div[class*="location-modal"]');
        if (locationModal) {
            const useLocationBtn = await page.$('button:has-text("Use"), button:has-text("Detect")');
            if (useLocationBtn) {
                await useLocationBtn.click();
                await page.waitForTimeout(2000);
            }
        }
    } catch (e) { }
}

async function captureInstamartPrices(page) {
    try {
        await page.waitForSelector('div[class*="product"], div[data-testid="product-card"]', { timeout: 10000 });
    } catch (e) { return []; }

    await page.waitForTimeout(2000);

    const productCards = await page.$$('div[data-testid="product-card"], div[class*="styles_productCardContainer"]');

    const products = [];

    for (const card of productCards) {
        try {
            const nameElement = await card.$('div[data-testid="product-name"], div[class*="styles_productName"], div[class*="title"]');
            const productName = await nameElement?.textContent();

            if (!productName) continue;

            const priceElement = await card.$('div[data-testid="product-price"], span[class*="styles_price"], span[class*="price"]');
            let price = 0;
            let method = 'DOM';
            let confidence = 100;

            if (priceElement) {
                const priceText = await priceElement.textContent();
                price = extractNumber(priceText);
            }

            // OCR Fallback
            if (!price) {
                const ScreenshotTarget = priceElement || card;
                if (ScreenshotTarget) {
                    // console.log(`[Instamart] OCR scanning for: ${productName.trim().substring(0, 20)}...`);
                    const screenshot = await ScreenshotTarget.screenshot({ type: 'png' });
                    const ocrResult = await extractPriceFromScreenshot(screenshot);

                    if (ocrResult && ocrResult.price) {
                        price = ocrResult.price;
                        confidence = ocrResult.confidence;
                        method = 'OCR';
                    }
                }
            }

            if (price) {
                const imgElement = await card.$('img');
                const image = imgElement ? await imgElement.getAttribute('src') : '';

                products.push({
                    name: productName.trim(),
                    price: price,
                    image: image,
                    confidence: confidence,
                    method: method,
                    platform: 'instamart'
                });
            }

        } catch (error) { continue; }
    }

    return products;
}

// --- BigBasket API Scraper ---
async function scrapeBigBasketAPI(query) {
    try {
        const url = `https://www.bigbasket.com/product-list-service/products/v1/product-list-service/products?slug=${encodeURIComponent(query)}&page=1&tab_type=["all"]&sorted_on=popularity&list_type=ps`;

        const { browser } = await createStealthBrowser();
        const page = await browser.newPage();
        await injectStealthScripts(page);

        console.log(`[BigBasket API] Fetching ${url}...`);
        const response = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 15000 });

        let products = [];
        try {
            const json = await response.json();
            if (json && json.tab_info && json.tab_info[0] && json.tab_info[0].product_info && json.tab_info[0].product_info.products) {
                products = json.tab_info[0].product_info.products.map(p => ({
                    name: p.p_desc,
                    price: parseFloat(p.sp),
                    image: p.p_img_url,
                    method: 'API',
                    platform: 'bigbasket',
                    available: true
                }));
            }
        } catch (e) { console.log("[BigBasket API] JSON Parse Error"); }

        await browser.close();

        if (products.length > 0) {
            console.log(`[BigBasket API] Found ${products.length} products`);
            return { success: true, data: products, method: 'API' };
        }
    } catch (e) {
        console.log(`[BigBasket API] Error: ${e.message}`);
    }
    return { success: false, error: 'API Failed', data: [] };
}

async function scrapeInstamart(query, location) {
    const { browser, proxy } = await createStealthBrowser();
    try {
        const context = await createStealthContext(browser, location);
        const page = await context.newPage();
        await injectStealthScripts(page);

        console.log("[Instamart] Navigating to homepage...");
        await page.goto('https://www.swiggy.com/instamart', { waitUntil: 'domcontentloaded', timeout: 30000 });

        await handleInstamartLocationSetup(page);

        console.log("[Instamart] Using UI Search...");
        const searchInputSelector = 'div[class*="Search"], input[placeholder*="Search"]';

        try {
            await page.click(searchInputSelector);
        } catch (e) {
            await page.keyboard.press('/');
        }

        await page.waitForTimeout(1000);

        const realInput = await page.$('input[type="text"], input[class*="Search"]');
        if (realInput) {
            await realInput.fill(query);
            await page.waitForTimeout(1000);
            await page.keyboard.press('Enter');
            await page.waitForTimeout(5000);
            try { await page.waitForSelector('div[data-testid*="product-card"]', { timeout: 10000 }); } catch (e) { }
        } else {
            console.log("[Instamart] Could not find search input.");
        }

        const products = await captureInstamartPrices(page);
        console.log(`[Instamart] Captured ${products.length} products`);

        return {
            success: true,
            platform: 'instamart',
            data: products,
            method: products.some(p => p.method === 'OCR') ? 'Mixed (OCR+DOM)' : 'DOM'
        };

    } catch (error) {
        console.log(`[Instamart] Error: ${error.message}`);
        try { await page.screenshot({ path: 'instamart_error.png', fullPage: true }); } catch (e) { }
        return { success: false, platform: 'instamart', data: [], error: error.message };
    } finally {
        await browser.close();
    }
}

// ============================================================================
// MAIN EXECUTION (CLI)
// ============================================================================

const LOCATIONS = {
    'delhi': { lat: 28.6139, lng: 77.2090 },
    'mumbai': { lat: 19.0760, lng: 72.8777 },
    'bangalore': { lat: 12.9716, lng: 77.5946 }
};

async function main() {
    const args = process.argv.slice(2);
    const query = args[0];

    if (!query) {
        console.log("Usage: node ocr_scraper.js <product_name>");
        return;
    }

    console.log(`🔍 Searching for "${query}" using OCR Scraper...`);

    const location = LOCATIONS['delhi'];

    console.log("Starting BigBasket scrape...");
    const bbResult = await scrapeBigBasket(query, location);
    console.log("BigBasket finished.");

    console.log("Starting Instamart scrape...");
    const imResult = await scrapeInstamart(query, location);
    console.log("Instamart finished.");

    console.log("\n==================================");
    console.log("       SCRAPING RESULTS");
    console.log("==================================");

    console.log(`\n[BigBasket] Found ${bbResult.data.length} products`);
    if (bbResult.data.length > 0) {
        bbResult.data.slice(0, 3).forEach(p =>
            console.log(`  - ${p.name} : ₹${p.price} (${p.method})`)
        );
    } else if (bbResult.error) {
        console.log(`  Error: ${bbResult.error}`);
    }

    console.log(`\n[Instamart] Found ${imResult.data.length} products`);
    if (imResult.data.length > 0) {
        imResult.data.slice(0, 3).forEach(p =>
            console.log(`  - ${p.name} : ₹${p.price} (${p.method})`)
        );
    } else if (imResult.error) {
        console.log(`  Error: ${imResult.error}`);
    }
    console.log("\nDone.");
}

// Check if running directly
if (require.main === module) {
    main().catch(console.error);
}

module.exports = {
    scrapeBigBasket,
    scrapeInstamart,
    scrapeBigBasketAPI
};
