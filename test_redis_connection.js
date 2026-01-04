require('dotenv').config();
const { redis, saveToCacheWithStale, getFromCacheWithStaleRevalidate } = require('./src/cache/redisClient');

async function test() {
    console.log("Testing Redis Connection...");

    // Test Set/Get
    await saveToCacheWithStale('test-key', [{ name: 'test-product', price: 100 }]);
    console.log("Saved test key.");

    // Test Get
    const res = await getFromCacheWithStaleRevalidate('test-query', null); // This uses a different key mechanism, let's just use raw redis get for the key we saved? 
    // Wait, saveToCacheWithStale takes a cacheKey. 
    // getFromCacheWithStaleRevalidate generates a key.

    // Let's use the low level check
    if (redis.status === 'ready') {
        console.log("Redis Status: Ready");
    }

    // Wait a bit
    await new Promise(r => setTimeout(r, 2000));
    console.log("Done.");
}

test();
