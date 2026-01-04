const { scrapeBigBasket: scrapeBBNode } = require('../scrapers/ocr_scraper');
const { scrapeMobile } = require('../scrapers/mobile_bridge');

/**
 * BigBasket Scraper via Node.js OCR Engine (Playwright + Tesseract)
 */
async function scrapeBigBasket(query, location) {
    console.log(`[BigBasket] searching for "${query}"...`);
    try {
        // Try Mobile Bridge first (New!)
        const mobileResults = await scrapeMobile('bigbasket', query);
        if (mobileResults && mobileResults.length > 0) {
            return mobileResults.map(p => ({
                ...p,
                source: 'bigbasket',
                available: true
            }));
        }

        const result = await scrapeBBNode(query, location);
        if (result.success) {
            console.log(`[BigBasket] Found ${result.data.length} products`);
            // Format for engine.js expected output
            return result.data.map(p => ({
                name: p.name,
                price: p.price,
                image: p.image || '', // Ensure image present
                link: '', // Optional
                weight: '', // Optional
                source: 'bigbasket',
                available: true
            }));
        } else {
            console.error(`[BigBasket] Error: ${result.error}`);
            return [];
        }
    } catch (e) {
        console.error(`[BigBasket] Unexpected error: ${e.message}`);
        return [];
    }
}

module.exports = { scrapeBigBasket };
