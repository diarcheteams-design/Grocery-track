/**
 * Groups similar products from different platforms with variant support (Quantity)
 * @param {Array} productsArray 
 */
function matchProducts(productsArray) {
    if (!productsArray || productsArray.length === 0) return [];

    const groups = [];

    // Helper to extract volume/quantity (e.g., "500 ml", "1kg", "1 L")
    const extractQuantity = (str) => {
        if (!str) return '';
        const match = str.match(/(\d+(?:\.\d+)?)\s*(ml|l|kg|g|gm|unit|pcs|pc|pack|litres|litre|lb)\b/i);

        if (match) {
            let qty = parseFloat(match[1]);
            let unit = match[2].toLowerCase();
            if (unit === 'litres' || unit === 'litre') unit = 'l';
            if (unit === 'gm' || unit === 'gms') unit = 'g';
            if (unit === 'pcs' || unit === 'pc') unit = 'unit';
            if (unit === 'kg') return `${qty * 1000}g`;
            if (unit === 'l') return `${qty * 1000}ml`;
            return `${qty}${unit}`;
        }
        return 'standard';
    };

    // Helper to get image "fingerprint" - extracting filename or last path segment
    const getImageFingerprint = (url) => {
        if (!url) return null;
        try {
            const parts = url.split('/');
            const lastPart = parts[parts.length - 1].split('?')[0];
            // If it's a very long random hash, maybe not useful, but filenames like "oreo_vanilla.jpg" are great
            if (lastPart.length > 5 && (lastPart.includes('.') || lastPart.length < 50)) {
                return lastPart.toLowerCase();
            }
        } catch (e) { }
        return null;
    };

    // Helper to get normalized base name
    const getNormalizedBaseName = (str) => {
        let normalized = str.toLowerCase();
        normalized = normalized.replace(/\([^)]*\)/g, ' ');

        const noiseWords = [
            'pouch', 'pack', 'fresh', 'shelf', 'life', 'days', 'new', 'offer', 'combo', 'value', 'brand', 'best',
            'packet', 'bottles', 'bottle', 'organic', 'premium', 'original', 'rich', 'biscuits', 'cookies',
            'sandwich', 'creme', 'cream', 'homogenised', 'toned', 'pasteurized', 'super', 'classic'
        ];
        noiseWords.forEach(word => {
            const regex = new RegExp(`\\b${word}\\b`, 'gi');
            normalized = normalized.replace(regex, ' ');
        });

        // Remove quantity
        normalized = normalized.replace(/(\d+(?:\.\d+)?)\s*(ml|l|kg|g|gm|unit|pcs|pc|pack|litres|litre|lb)\b/gi, ' ');

        normalized = normalized.replace(/[^a-z0-9\s]/g, ' ').replace(/\s+/g, ' ').trim();
        return normalized;
    };

    const getTokens = (str) => str.split(/\s+/).filter(x => x.length > 2);

    for (const product of productsArray) {
        if (!product.name) continue;

        let qty = product.unit ? extractQuantity(product.unit) : extractQuantity(product.name);
        if (qty === 'standard') qty = extractQuantity(product.name);

        const baseName = getNormalizedBaseName(product.name);
        const pTokens = getTokens(baseName);
        const pImgFingerprint = getImageFingerprint(product.image);

        // Dynamic Brand Detection (first 1-2 words are usually brand)
        const pBrand = pTokens.length > 0 ? pTokens[0] : null;

        let bestMatchGroup = null;
        let maxSim = 0;

        for (const group of groups) {
            const rTokens = getTokens(group.baseName);
            const rImgFingerprint = getImageFingerprint(group.image);
            const rBrand = rTokens.length > 0 ? rTokens[0] : null;

            // 1. Image Check (Strongest Signal)
            let imageMatched = false;
            if (pImgFingerprint && rImgFingerprint && pImgFingerprint === rImgFingerprint) {
                imageMatched = true;
            }

            // 2. Token Matching with Weights
            const pSet = new Set(pTokens);
            const rSet = new Set(rTokens);
            const intersection = pTokens.filter(t => rSet.has(t));

            // Jaccard-ish sim
            let sim = (intersection.length * 2) / (pTokens.length + rTokens.length);

            // 3. Brand Matching
            let brandMatch = (pBrand && rBrand && pBrand === rBrand);

            // Weights: Unique words like "Oreo" vs common "Milk"
            const uniqueKeywords = ['oreo', 'maggi', 'lays', 'kurkure', 'dairy milk', 'parle g', 'tide', 'surf excel'];
            const pUnique = uniqueKeywords.some(k => baseName.includes(k));
            const rUnique = uniqueKeywords.some(k => group.baseName.includes(k));

            // Decision Matrix
            let isMatch = false;
            if (imageMatched) isMatch = true;
            else if (brandMatch && sim > 0.4) isMatch = true;
            else if (sim > 0.7) isMatch = true;
            else if (pUnique && rUnique && brandMatch && sim > 0.3) isMatch = true;

            if (isMatch) {
                if (sim > maxSim || imageMatched) {
                    maxSim = imageMatched ? 1.0 : sim;
                    bestMatchGroup = group;
                    if (imageMatched) break; // Image is definitive
                }
            }
        }

        if (bestMatchGroup) {
            if (!bestMatchGroup.variants[qty]) bestMatchGroup.variants[qty] = [];
            const existingIdx = bestMatchGroup.variants[qty].findIndex(p => p.platform === product.platform);

            if (existingIdx !== -1) {
                if (product.price < bestMatchGroup.variants[qty][existingIdx].price) {
                    bestMatchGroup.variants[qty][existingIdx] = product;
                }
            } else {
                bestMatchGroup.variants[qty].push(product);
            }

            // Update display name/image if this one is "cleaner"
            if (bestMatchGroup.displayName.length < 5 || /^\d/.test(bestMatchGroup.displayName)) {
                bestMatchGroup.displayName = product.name;
                bestMatchGroup.image = product.image || bestMatchGroup.image;
            }
        } else {
            let cleanName = product.name
                .replace(/\([^)]*\)/g, '')
                .replace(/(\d+(?:\.\d+)?)\s*(ml|l|kg|g|gm|unit|pcs|pc|pack|litres|litre|lb)\b/gi, '')
                .trim();

            groups.push({
                baseName: baseName,
                displayName: cleanName || product.name,
                image: product.image,
                variants: { [qty]: [product] }
            });
        }
    }

    return groups.map(group => {
        Object.keys(group.variants).forEach(q => {
            group.variants[q].sort((a, b) => a.price - b.price);
        });
        const allPrices = Object.values(group.variants).flatMap(v => v.map(p => p.price));
        group.bestPriceOverall = Math.min(...allPrices);
        const bestVariantKey = Object.keys(group.variants)[0];
        const bestItem = group.variants[bestVariantKey]?.find(p => p.price === group.bestPriceOverall);
        group.bestPlatform = bestItem ? bestItem.platform : '';
        return group;
    }).filter(g => g.displayName.length > 1 && !/^[0-9₹]+$/.test(g.displayName))
        .sort((a, b) => a.bestPriceOverall - b.bestPriceOverall);
}

module.exports = { matchProducts };
