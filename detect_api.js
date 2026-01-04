const { chromium } = require('playwright');

(async () => {
    const browser = await chromium.launch({ headless: false }); // Headless false to see what's happening
    const context = await browser.newContext({
        viewport: { width: 1280, height: 720 },
        userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    });
    const page = await context.newPage();

    console.log('Starting network interception...');

    page.on('response', async response => {
        const url = response.url();
        const contentType = response.headers()['content-type'] || '';

        // Filter for JSON responses that might contain product data
        if (contentType.includes('application/json') && !url.includes('google') && !url.includes('segment')) {
            if (url.includes('search') || url.includes('products') || url.includes('listing')) {
                console.log(`\n[POTENTIAL API] found: ${url}`);
                console.log('Request Headers:', JSON.stringify(response.request().headers(), null, 2));
                try {
                    // Clone valid JSON response
                    const json = await response.json();
                    // Log a snippet to confirm content
                    const preview = JSON.stringify(json).substring(0, 200);
                    console.log(`Response Preview: ${preview}...`);
                } catch (e) {
                    console.log('Could not parse JSON');
                }
            }
        }
    });

    try {
        console.log('Navigating to Blinkit Search...');
        await page.goto('https://blinkit.com/s/?q=milk', { waitUntil: 'networkidle' });
        console.log('Page loaded. Waiting 10s for any lazy requests...');
        await page.waitForTimeout(10000);
    } catch (error) {
        console.error('Error:', error.message);
    } finally {
        await browser.close();
    }
})();
