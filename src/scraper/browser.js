const { firefox } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();
const UserAgent = require('user-agents');

// Enable stealth plugin
firefox.use(stealth);

// Simple in-memory proxy pool for now
// In production, this would be fetched from an external source or API
let freeProxyPool = [];

async function getRandomProxy() {
    if (freeProxyPool.length === 0) {
        return null;
    }
    const randomIndex = Math.floor(Math.random() * freeProxyPool.length);
    return freeProxyPool[randomIndex];
}

/**
 * Creates a memory-optimized Firefox browser instance
 */
async function createOptimizedBrowser() {
    const proxy = await getRandomProxy();

    const launchOptions = {
        headless: true,
        args: [
            '--single-process', // 50% memory reduction
            '--no-sandbox',
            '--disable-dev-shm-usage',
            '--disable-gpu',
            '--disable-software-rasterizer'
        ],
        firefoxUserPrefs: {
            'permissions.default.image': 2, // Disable images (faster load)
            'dom.ipc.plugins.enabled.libflashplayer.so': false
        }
    };

    if (proxy) {
        launchOptions.proxy = { server: proxy };
    }

    try {
        const browser = await firefox.launch(launchOptions);
        return { browser, proxy };
    } catch (error) {
        console.error("Failed to launch browser:", error);
        throw error;
    }
}

/**
 * Creates a new browser context with overridden geolocation
 */
async function createContextWithLocation(browser, latitude, longitude) {
    const userAgent = new UserAgent({ deviceCategory: 'desktop' });
    
    const context = await browser.newContext({
        geolocation: {
            latitude: parseFloat(latitude),
            longitude: parseFloat(longitude)
        },
        permissions: ['geolocation'],
        userAgent: userAgent.toString(),
        viewport: { width: 1920, height: 1080 },
        locale: 'en-IN',
        timezoneId: 'Asia/Kolkata',
        extraHTTPHeaders: {
            'Accept-Language': 'en-IN,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
        }
    });

    return context;
}

module.exports = {
    createOptimizedBrowser,
    createContextWithLocation,
    getRandomProxy
};
