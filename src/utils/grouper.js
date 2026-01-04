// src/utils/grouper.js
class Grouper {
  static groupByBrand(allProducts) {
    const brandMap = {};

    Object.entries(allProducts).forEach(([platform, products]) => {
      products.forEach(product => {
        const brand = product.brand;

        if (!brandMap[brand]) {
          brandMap[brand] = {
            brand,
            name: product.name,
            prices: []
          };
        }

        brandMap[brand].prices.push({
          platform,
          platformName: platform.charAt(0).toUpperCase() + platform.slice(1),
          price: product.price,
          available: product.available,
          url: '' // Placeholder - would be populated with actual product URLs
        });
      });
    });

    // Calculate best price for each brand
    return Object.values(brandMap).map(item => {
      const availablePrices = item.prices.filter(p => p.available && p.price > 0);
      const bestPrice = availablePrices.length > 0
        ? Math.min(...availablePrices.map(p => p.price))
        : 0;

      const bestPlatform = item.prices.find(p => p.price === bestPrice && p.available);

      return {
        ...item,
        bestPrice,
        bestPlatform: bestPlatform || item.prices[0]
      };
    }).sort((a, b) => a.bestPrice - b.bestPrice);
  }
}

module.exports = Grouper;