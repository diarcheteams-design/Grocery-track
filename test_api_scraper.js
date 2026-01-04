const { scrapeBlinkitAPI } = require('./src/scraper/api_scraper');

(async () => {
    // Gurugram coordinates
    const lat = 28.4652;
    const lon = 77.0616;
    const query = 'milk';

    console.log('Testing Blinkit API Scraper...');
    const results = await scrapeBlinkitAPI(query, lat, lon);

    console.log(`\nFound ${results.length} matched products:`);
    results.forEach(p => {
        console.log(`- ${p.title} | ₹${p.price} | ${p.unit}`);
    });

    if (results.length > 0) {
        console.log('\nSUCCESS: API Scraper is working!');
    } else {
        console.log('\nFAILURE: No results found. Check headers or IP blocking.');
    }
})();
