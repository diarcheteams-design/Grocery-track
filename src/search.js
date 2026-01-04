const { getFromCacheWithStaleRevalidate, saveToCacheWithStale, generateCacheKey } = require('./cache/redisClient');
const { performProgressiveScrape } = require('./scraper/engine');
const { matchProducts } = require('./utils/productMatcher');

// Keep track of active active background revalidations to avoid duplicates
const activeRevalidations = new Set();

// Background revalidation
async function triggerBackgroundRevalidation(query, location, cacheKey) {
    if (activeRevalidations.has(cacheKey)) return;

    activeRevalidations.add(cacheKey);
    console.log(`Starting background revalidation for ${cacheKey}`);

    try {
        const matchedProducts = await performProgressiveScrape(query, location, () => { });

        if (matchedProducts && matchedProducts.length > 0) {
            await saveToCacheWithStale(cacheKey, matchedProducts);
            console.log(`Background revalidation complete for ${cacheKey}`);
        }
    } catch (error) {
        console.error(`Background revalidation failed: ${error}`);
    } finally {
        activeRevalidations.delete(cacheKey);
    }
}

async function performProgressiveSearch(query, location, sendUpdate) {
    sendUpdate({
        status: 'loading',
        message: 'Searching across platforms...',
        progress: 0
    });

    const allResults = [];
    let completedPlatforms = 0;
    const TOTAL_PLATFORMS = 7; // Updated count

    const onPartialResult = (platform, products) => {
        completedPlatforms++;

        if (products && products.length > 0) {
            allResults.push(...products);

            const partialMatched = matchProducts(allResults);

            sendUpdate({
                status: 'partial',
                progress: (completedPlatforms / TOTAL_PLATFORMS) * 100,
                completedPlatforms: completedPlatforms,
                data: partialMatched,
                message: `Loaded ${completedPlatforms} platforms`
            });
        }
    };

    const matchedProducts = await performProgressiveScrape(query, location, onPartialResult);

    // Cache the final results
    const cacheKey = generateCacheKey(query, location);
    await saveToCacheWithStale(cacheKey, matchedProducts);

    sendUpdate({
        status: 'complete',
        source: 'fresh',
        progress: 100,
        data: matchedProducts,
        message: 'All platforms loaded • Fresh data'
    });
}

/**
 * Express Handler for SSE Search
 */
async function handleUserSearch(req, res) {
    const { q: query, lat, lng, city, area, pincode } = req.query;

    if (!query || !lat || !lng) {
        return res.status(400).json({ error: 'Missing query, lat, or lng' });
    }

    const location = {
        lat: parseFloat(lat),
        lng: parseFloat(lng),
        city: city || '',
        area: area || '',
        pincode: pincode || ''
    };

    // SSE Headers with mobile compatibility
    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache, no-transform');
    res.setHeader('Connection', 'keep-alive');
    res.setHeader('X-Accel-Buffering', 'no'); // Disable buffering for Nginx/Proxies
    res.setHeader('Access-Control-Allow-Origin', '*'); // Extra CORS safety for SSE
    res.flushHeaders();

    const sendUpdate = (data) => {
        res.write(`data: ${JSON.stringify(data)}\n\n`);
    };

    try {
        // Step 1: Check Cache
        const cacheResult = await getFromCacheWithStaleRevalidate(query, location);

        if (cacheResult.strategy === 'FRESH') {
            sendUpdate({
                status: 'complete',
                source: 'cache',
                age: cacheResult.age,
                data: cacheResult.data,
                message: `Cached • ${Math.floor((300 - cacheResult.age) / 60)}m remaining`
            });
            res.end();
            return;
        }

        if (cacheResult.strategy === 'STALE') {
            // Return stale data immediately
            sendUpdate({
                status: 'complete',
                source: 'stale-cache',
                age: cacheResult.age,
                data: cacheResult.data,
                message: 'Updating prices in background...'
            });
            res.end();

            // Trigger background refresh
            triggerBackgroundRevalidation(query, location, cacheResult.key);
            return;
        }

        // MISS or EXPIRED -> Real-time scrape
        await performProgressiveSearch(query, location, sendUpdate);
        res.end();

    } catch (error) {
        console.error("Search Error:", error);
        sendUpdate({
            status: 'error',
            message: 'Search failed'
        });
        res.end();
    }
}

module.exports = { handleUserSearch };
