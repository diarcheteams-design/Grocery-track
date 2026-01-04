const { scrapeInstamart: scrapeIMNode } = require('../scrapers/ocr_scraper');
const { scrapeMobile } = require('../scrapers/mobile_bridge');

/**
 * Instamart Scraper via Node.js OCR Engine (Playwright + Tesseract)
 */
async function scrapeInstamart(query, location) {
    console.log(`[Instamart] searching for "${query}"...`);
    try {
        // Try Mobile Bridge first (New!)
        const mobileResults = await scrapeMobile('instamart', query);
        if (mobileResults && mobileResults.length > 0) {
            return mobileResults.map(p => ({
                ...p,
                source: 'instamart',
                available: true
            }));
        }

        const result = await scrapeIMNode(query, location);
        if (result.success) {
            console.log(`[Instamart] Found ${result.data.length} products`);
            // Format for engine.js expected output
            return result.data.map(p => ({
                name: p.name,
                price: p.price,
                image: p.image || '', // Ensure image present
                link: '', // Optional
                weight: '', // Optional
                source: 'instamart',
                available: true
            }));
        } else {
            console.error(`[Instamart] Error: ${result.error}`);
            return [];
        }
    } catch (e) {
        console.error(`[Instamart] Unexpected error: ${e.message}`);
        return [];
    }
}

module.exports = { scrapeInstamart };
