const puppeteer = require('puppeteer-extra');
const StealthPlugin = require('puppeteer-extra-plugin-stealth');
const config = require('../config/platforms');

// Use stealth plugin to avoid detection
puppeteer.use(StealthPlugin());

/**
 * Creates and configures a Puppeteer browser instance
 */
async function createBrowser() {
  const browser = await puppeteer.launch({
    headless: config.headless ? 'new' : false,
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--disable-accelerated-2d-canvas',
      '--disable-gpu',
      '--window-size=1920x1080',
      '--disable-web-security',
      '--disable-features=VizDisplayCompositor'
    ]
  });

  return browser;
}

/**
 * Creates and configures a Puppeteer page with anti-bot measures
 */
async function createPage(browser) {
  const page = await browser.newPage();

  // Set viewport
  await page.setViewport({ width: 1920, height: 1080 });

  // Set user agent
  await page.setUserAgent(config.userAgent);

  // Block unnecessary resources if enabled
  if (config.blockResources) {
    await page.setRequestInterception(true);
    page.on('request', (req) => {
      const resourceType = req.resourceType();
      if (['image', 'stylesheet', 'font', 'media'].includes(resourceType)) {
        req.abort();
      } else {
        req.continue();
      }
    });
  }

  // Add extra stealth measures
  await page.evaluateOnNewDocument(() => {
    Object.defineProperty(navigator, 'webdriver', {
      get: () => undefined,
    });
  });

  return page;
}

module.exports = {
  createBrowser,
  createPage
};