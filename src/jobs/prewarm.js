const { performProgressiveScrape } = require('../scraper/engine');
const { saveToCacheWithStale, generateCacheKey, redis } = require('../cache/redisClient');
const { matchProducts } = require('../utils/productMatcher');

const popularProducts = [
    'milk', 'bread', 'eggs', 'butter', 'curd',
    'chicken', 'paneer', 'rice', 'atta', 'oil'
];

const popularLocations = [
    { lat: 12.9716, lng: 77.5946, name: 'Bangalore-Koramangala' },
    { lat: 19.0760, lng: 72.8777, name: 'Mumbai-Andheri' },
    { lat: 28.5355, lng: 77.3910, name: 'Delhi-Noida' }
];

function randomBetween(min, max) {
    return Math.floor(Math.random() * (max - min + 1) + min);
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function prewarmCache() {
    if (redis.status !== 'ready') {
        console.log("Redis not ready, skipping pre-warm");
        return;
    }

    console.log(`Starting pre-warm cycle for ${popularLocations.length} locations and ${popularProducts.length} products...`);

    for (const location of popularLocations) {
        console.log(`Pre-warming for location: ${location.name}`);

        for (const product of popularProducts) {
            const cacheKey = generateCacheKey(product, location);

            try {
                // Check if we really need to refresh
                const cachedData = await redis.get(cacheKey);
                if (cachedData) {
                    const parsed = JSON.parse(cachedData);
                    // If fresh, skip
                    if (Date.now() < parsed.freshUntil) {
                        console.log(`Skipping ${product} (Fresh)`);
                        continue;
                    }
                }

                console.log(`Refreshing ${product}...`);

                // Scrape
                const results = await performProgressiveScrape(product, location, () => { });

                // Match
                const allProducts = results.flatMap(r => r.data || []);
                const matchedProducts = matchProducts(allProducts);

                if (matchedProducts.length > 0) {
                    await saveToCacheWithStale(cacheKey, matchedProducts);
                    console.log(`Saved ${matchedProducts.length} groups for ${product}`);
                }

                // Rate limit protection
                await sleep(randomBetween(5000, 10000));

            } catch (e) {
                console.error(`Failed to prewarm ${product} at ${location.name}:`, e.message);
            }
        }
    }
    console.log("Pre-warm cycle complete!");
}

if (require.main === module) {
    prewarmCache()
        .then(() => process.exit(0))
        .catch(e => {
            console.error(e);
            process.exit(1);
        });
}

module.exports = { prewarmCache };
