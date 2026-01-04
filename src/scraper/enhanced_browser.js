const { chromium } = require('playwright-extra');
const StealthPlugin = require('puppeteer-extra-plugin-stealth');
const AnonymizeUA = require('puppeteer-extra-plugin-anonymize-ua');

// Apply plugins globally
chromium.use(StealthPlugin());
chromium.use(AnonymizeUA());

// Simple proxy rotation (placeholder)
// In a real scenario, this would connect to a proxy provider
const PROXY_POOL = []; // Add proxy URLs here if you have them

async function getRandomProxy() {
    if (PROXY_POOL.length === 0) return null;
    return PROXY_POOL[Math.floor(Math.random() * PROXY_POOL.length)];
}

/**
 * Creates an enhanced Chromium browser instance designed for stealth
 */
async function createEnhancedBrowser() {
    const proxy = await getRandomProxy();

    const launchOptions = {
        headless: true, // Start true, user can toggle for debug
        args: [
            '--disable-blink-features=AutomationControlled',
            '--disable-web-security',
            '--disable-features=IsolateOrigins,site-per-process',
            '--disable-site-isolation-trials',
            '--disable-features=BlockInsecurePrivateNetworkRequests',
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-accelerated-2d-canvas',
            '--disable-gpu',
            '--window-size=1920,1080'
        ],
        ignoreDefaultArgs: ['--enable-automation']
    };

    if (proxy) {
        launchOptions.proxy = { server: proxy };
    }

    try {
        const browser = await chromium.launch(launchOptions);
        return { browser, proxy };
    } catch (error) {
        console.error("[EnhancedBrowser] Failed to launch:", error);
        throw error;
    }
}

module.exports = { createEnhancedBrowser };
