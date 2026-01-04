const { COMMON_INDIAN_BRANDS, COMMON_INDIAN_BRANDS_LOWER } = require('../config/brands');

class Parser {
  /**
   * Extracts brand name from product name
   * @param {string} productName - The full product name
   * @returns {string} The extracted brand name
   */
  static extractBrand(productName) {
    if (!productName) return 'Unknown';
    
    const lowerProductName = productName.toLowerCase();
    
    // Look for known brands in the product name
    for (let i = 0; i < COMMON_INDIAN_BRANDS_LOWER.length; i++) {
      const brand = COMMON_INDIAN_BRANDS_LOWER[i];
      if (lowerProductName.includes(brand)) {
        return COMMON_INDIAN_BRANDS[i]; // Return the original case brand name
      }
    }
    
    // If no known brand found, return the first word as brand
    const words = productName.trim().split(/\s+/);
    return words.length > 0 ? words[0] : 'Unknown';
  }

  /**
   * Parses price from text and extracts numeric value
   * @param {string} priceText - Raw price text from the page
   * @returns {number|null} Numeric price value or null if not found
   */
  static parsePrice(priceText) {
    if (!priceText) return null;
    
    // Remove all non-digit and non-decimal characters except ₹, Rs, rupees
    const cleaned = priceText.replace(/[^\d.,₹Rsrupees]/gi, '');
    
    // Extract price with various formats: ₹100, Rs.100, 100.00, etc.
    const priceMatch = cleaned.match(/(?:₹|Rs\.?|rupees)?\s*(\d+(?:[.,]\d{2})?)/i);
    
    if (priceMatch && priceMatch[1]) {
      // Replace comma with dot for decimal parsing
      const priceStr = priceMatch[1].replace(',', '.');
      const price = parseFloat(priceStr);
      return isNaN(price) ? null : Math.round(price * 100) / 100; // Round to 2 decimals
    }
    
    return null;
  }

  /**
   * Extracts unit/quantity from product name
   * @param {string} productName - The full product name
   * @returns {string} The unit/quantity (e.g., "1L", "500g", "1kg")
   */
  static extractUnit(productName) {
    if (!productName) return '';
    
    // Look for common quantity patterns
    const unitPatterns = [
      /(\d+)\s*(ml|l|ltr|liter|litre)/i,   // Volume: ml, l, L, liter, litre
      /(\d+)\s*(g|kg|gram|kilogram)/i,     // Weight: g, kg, gram, kilogram
      /(\d+)\s*(pc|pcs|piece|pieces)/i,    // Pieces: pc, pcs, piece, pieces
      /(\d+)\s*(mg|microgram)/i,           // Small weights: mg, microgram
      /(\d+)\s*(oz|ounce)/i,               // Imperial: oz, ounce
      /(\d+)\s*x\s*(\d+)\s*(ml|g|kg)/i,   // Pack sizes: 2x500ml, 6x100g
    ];
    
    for (const pattern of unitPatterns) {
      const match = productName.match(pattern);
      if (match) {
        // For pack sizes like "6x100g", return the full match
        if (match[0].includes('x')) {
          return match[0].trim();
        }
        // For regular sizes like "500ml", return the full match
        return match[0].trim();
      }
    }
    
    // If no specific unit found, return empty string
    return '';
  }

  /**
   * Normalizes product name by removing extra spaces and standardizing format
   * @param {string} productName - The raw product name
   * @returns {string} The normalized product name
   */
  static normalizeProductName(productName) {
    if (!productName) return '';
    
    // Remove extra whitespace and normalize
    return productName.trim()
      .replace(/\s+/g, ' ')
      .replace(/[\t\n\r]/g, ' ')
      .trim();
  }
}

module.exports = Parser;