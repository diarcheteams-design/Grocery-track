const { scrapeBlinkit } = require('./blinkit_scraper');
const { scrapeZepto } = require('./zepto_scraper');
const { scrapeJioMart } = require('./jiomart_scraper');
const { scrapeFlipkartMinutes } = require('./flipkart_minutes_scraper');
const { scrapeDMart } = require('./dmart_scraper');
const { scrapeBigBasket } = require('./bb_scraper');
const { scrapeInstamart } = require('./swiggy_scraper');
const { scrapeQuickCompare } = require('../scrapers/quickcompare_scraper');
const { getFromCacheWithStaleRevalidate, saveToCacheWithStale, generateCacheKey } = require('../cache/redisClient');
const { matchProducts } = require('../utils/productMatcher');

const PLATFORM_TIERS = {
    // Blinkit is the only standalone primary
    PRIMARY: ['blinkit'],
    // All others are now handled via QuickCompare primary flow
    OTHERS: ['zepto', 'flipkart_minutes', 'jiomart', 'dmart', 'bigbasket', 'instamart']
};

/**
 * Pure Playwright Scraper Orchestrator
 */
async function scrapePlatform(platform, query, location) {
    try {
        let results = [];

        // Dynamic Dispatch
        if (platform === 'flipkart_minutes') results = await scrapeFlipkartMinutes(query, location);
        else if (platform === 'jiomart') results = await scrapeJioMart(query, location);
        else if (platform === 'dmart') results = await scrapeDMart(query, location);
        else if (platform === 'blinkit') results = await scrapeBlinkit(query, location);
        else if (platform === 'zepto') results = await scrapeZepto(query, location);
        else if (platform === 'bigbasket') results = await scrapeBigBasket(query, location);
        else if (platform === 'instamart') results = await scrapeInstamart(query, location);

        return results;
    } catch (err) {
        console.error(`[Engine] Error scraping ${platform}:`, err.message);
    }
    return [];
}

/**
 * Orchestrator with Stale-While-Revalidate Caching and Progressive Streaming
 */
async function performProgressiveScrape(searchQuery, userLocation, streamCallback) {
    const cacheKey = generateCacheKey(searchQuery, userLocation);
    const cached = await getFromCacheWithStaleRevalidate(searchQuery, userLocation);

    // FRESH HIT
    if (cached.strategy === 'FRESH') return cached.data;

    // STALE HIT
    if (cached.strategy === 'STALE') {
        streamCallback('cache', cached.data);
    }

    let allResults = [];

    // Helper to refresh and aggregate
    const refreshPlatform = async (platform) => {
        try {
            const data = await scrapePlatform(platform, searchQuery, userLocation);
            if (data && data.length > 0) {
                const normalizedData = data.map(p => ({ ...p, platform })); // Ensure platform tag
                allResults = [...allResults, ...normalizedData];
                const matched = matchProducts(allResults);
                if (platform === 'zepto') console.log(`[Engine] Zepto matched. Results count: ${matched.length}`);
                streamCallback(platform, matched);
                return normalizedData;
            }
        } catch (e) {
            console.error(`[Engine] Error refreshing ${platform}:`, e);
        }
        return [];
    };

    // 1. Skip individual scrapers for trial purpose as requested
    console.log("[Engine] Trial mode: Skipping individual scrapers, using QuickCompare exclusively.");

    // 2. Scrape QuickCompare (Primary and Only Driver)
    console.log(`[Engine] Triggering QuickCompare...`);
    try {
        const qcResult = await scrapeQuickCompare(searchQuery, userLocation);
        if (qcResult.success && qcResult.data.length > 0) {
            const flattenedQC = [];
            qcResult.data.forEach(p => {
                Object.entries(p.prices).forEach(([platform, price]) => {
                    flattenedQC.push({
                        name: p.name,
                        price: price,
                        image: p.image,
                        platform: platform,
                        method: 'Primary',
                        available: true
                    });
                });
            });

            if (flattenedQC.length > 0) {
                allResults = flattenedQC;
                const matched = matchProducts(allResults);
                streamCallback('quickcompare', matched);
            }
        }
    } catch (qcErr) {
        console.error(`[Engine] QuickCompare failure:`, qcErr.message);
    }

    const finalMatched = matchProducts(allResults);

    // Save if valid
    if (allResults.length > 0) {
        await saveToCacheWithStale(cacheKey, finalMatched);
    }

    return finalMatched;
}

module.exports = {
    performProgressiveScrape,
    PLATFORM_TIERS
};
