// src/utils/logger.js
class Logger {
  static info(message) {
    console.log(`\x1b[36m${message}\x1b[0m`); // Cyan
  }

  static success(message) {
    console.log(`\x1b[32m✓ ${message}\x1b[0m`); // Green
  }

  static warn(message) {
    console.log(`\x1b[33m⚠ ${message}\x1b[0m`); // Yellow
  }

  static error(message) {
    console.log(`\x1b[31m✗ ${message}\x1b[0m`); // Red
  }

  static fetching(platform) {
    console.log(`${platform.color}[${platform.name}]\x1b[0m Fetching...`);
  }

  static fetched(platform, count, duration) {
    console.log(`${platform.color}[${platform.name}]\x1b[0m ✓ Found ${count} products (${duration}s)`);
  }

  static failed(platform, error) {
    console.log(`${platform.color}[${platform.name}]\x1b[0m ✗ Failed (${error})`);
  }

  static printSeparator() {
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  }

  static printHeader() {
    console.log('\x1b[1m\x1b[36m'); // Bright cyan
    console.log('╔════════════════════════════════════════════════════════╗');
    console.log('║          PRICE COMPARISON SCRAPER v1.0                ║');
    console.log('╚════════════════════════════════════════════════════════╝');
    console.log('\x1b[0m'); // Reset
  }

  static printResultsHeader(totalProducts) {
    console.log('\n\x1b[1m                   RESULTS (' + totalProducts + ' products found)\x1b[0m');
    this.printSeparator();
  }

  static printProductResult(product, index) {
    const colors = {
      reset: '\x1b[0m',
      bright: '\x1b[1m',
      green: '\x1b[32m',
      yellow: '\x1b[33m',
      blue: '\x1b[34m',
      red: '\x1b[31m',
      cyan: '\x1b[36m'
    };

    console.log(`${colors.bright}${index + 1}. ${product.brand}${colors.reset}`);
    console.log(`   Product: ${product.name.substring(0, 60)}...`);
    console.log(`   ${colors.green}Best Price: ₹${product.bestPrice}${colors.reset}`);
    console.log(`   Available on: ${product.bestPlatform.platformName}`);
    console.log(`   \nPrice Breakdown:`);

    product.prices
      .sort((a, b) => a.price - b.price)
      .forEach(p => {
        const statusColor = p.available ? colors.green : colors.red;
        const status = p.available ? '✓' : '✗';
        const priceColor = p.price === product.bestPrice ? colors.green : colors.reset;

        console.log(`      ${statusColor}${status}${colors.reset} ${p.platformName.padEnd(12)} ${priceColor}₹${p.price}${colors.reset}`);
      });

    console.log('');
  }
}

module.exports = Logger;