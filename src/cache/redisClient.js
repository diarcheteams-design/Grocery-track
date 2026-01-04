const Redis = require('ioredis');
const { Redis: UpstashRedis } = require('@upstash/redis');

// Configuration
const UPSTASH_URL = process.env.UPSTASH_REDIS_REST_URL;
const UPSTASH_TOKEN = process.env.UPSTASH_REDIS_REST_TOKEN;
const USE_UPSTASH = !!(UPSTASH_URL && UPSTASH_TOKEN);

let redis;
let isUpstash = false;

if (USE_UPSTASH) {
    console.log("[Redis] Using Upstash HTTP Client");
    try {
        redis = new UpstashRedis({
            url: UPSTASH_URL,
            token: UPSTASH_TOKEN,
        });
        isUpstash = true;
        // Mocking 'status' for compatibility
        redis.status = 'ready';
        // Mocking 'on' for compatibility (no-op)
        redis.on = () => { };
    } catch (e) {
        console.error("[Redis] Failed to initialize Upstash:", e);
    }
} else {
    // Default to local redis or TCP url
    console.log("[Redis] Using IORedis (TCP)");
    redis = new Redis(process.env.REDIS_URL || 'redis://localhost:6379', {
        lazyConnect: true,
        retryStrategy: (times) => Math.min(times * 50, 2000)
    });

    redis.on('error', (err) => {
        if (err.code !== 'ECONNREFUSED') console.error("Redis Error:", err.message);
    });
}

const cacheStructure = {
    fresh: 300,    // 5 minutes
    stale: 600     // 10 minutes
};

function generateCacheKey(query, location) {
    if (!location) return `qc:unknown:${query.toLowerCase().trim()}`;
    const roundedLat = Math.round(location.lat * 100) / 100;
    const roundedLng = Math.round(location.lng * 100) / 100;
    const normalizedQuery = query.toLowerCase().trim();
    return `qc:${roundedLat}_${roundedLng}:${normalizedQuery}`;
}

async function saveToCacheWithStale(cacheKey, data) {
    if (!redis || (redis.status !== 'ready' && !isUpstash)) return;

    const cacheData = {
        results: data,
        cachedAt: Date.now(),
        freshUntil: Date.now() + (cacheStructure.fresh * 1000),
        staleUntil: Date.now() + (cacheStructure.stale * 1000)
    };

    try {
        // Upstash HTTP API handles objects automatically if passed, but we want to store JSON string to match legacy behavior
        // Actually @upstash/redis automatically serializes objects (JSON.stringify), but ioredis expects string.
        // Let's explicitly stringify to be safe across both.
        const stringVal = JSON.stringify(cacheData);

        if (isUpstash) {
            await redis.set(cacheKey, stringVal, { ex: cacheStructure.stale });
        } else {
            await redis.set(cacheKey, stringVal);
            await redis.expire(cacheKey, cacheStructure.stale);
        }
    } catch (e) {
        console.error("Redis Set Error:", e.message);
    }
}

async function getFromCacheWithStaleRevalidate(searchQuery, location) {
    if (!redis || (redis.status !== 'ready' && !isUpstash)) {
        return { strategy: 'MISS', data: null, shouldFetch: true };
    }

    const cacheKey = generateCacheKey(searchQuery, location);

    try {
        let cachedData;
        if (isUpstash) {
            cachedData = await redis.get(cacheKey);
            // @upstash/redis automatically parses JSON if it looks like JSON.
            // If we stored it as string, it might return the object directly or the string depending on version.
            // Let's handle both.
            if (typeof cachedData === 'object' && cachedData !== null) {
                // Already parsed
            } else if (typeof cachedData === 'string') {
                cachedData = JSON.parse(cachedData);
            }
        } else {
            const raw = await redis.get(cacheKey);
            if (raw) cachedData = JSON.parse(raw);
        }

        if (!cachedData) {
            return { strategy: 'MISS', data: null, shouldFetch: true };
        }

        // Handle case where cachedData might be the direct object (Upstash) or parsed (IORedis)
        const parsed = cachedData;
        const now = Date.now();
        const age = Math.floor((now - parsed.cachedAt) / 1000);

        if (now < parsed.freshUntil) {
            return { strategy: 'FRESH', data: parsed.results, shouldFetch: false, age, key: cacheKey };
        } else if (now < parsed.staleUntil) {
            return { strategy: 'STALE', data: parsed.results, shouldFetch: false, age, key: cacheKey };
        } else {
            return { strategy: 'EXPIRED', data: parsed.results, shouldFetch: true, age, key: cacheKey };
        }
    } catch (e) {
        console.error("Redis Get Error:", e.message);
        return { strategy: 'MISS', data: null, shouldFetch: true };
    }
}

module.exports = {
    redis,
    saveToCacheWithStale,
    getFromCacheWithStaleRevalidate,
    generateCacheKey
};
