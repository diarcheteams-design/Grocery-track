const { scrapeBlinkit } = require('./src/scraper/blinkit_scraper');
const { scrapeZepto } = require('./src/scraper/zepto_scraper');

// Mock Location (Gurugram - where Blinkit/Zepto are most active)
const location = {
    lat: 28.4595,
    lng: 77.0266,
    city: 'Gurugram',
    area: 'DLF Phase 3',
    pincode: '122002'
};

const query = 'milk';

async function testPlatform(name, scraperFn) {
    console.log(`\n${'='.repeat(50)}`);
    console.log(`Testing ${name.toUpperCase()}`);
    console.log('='.repeat(50));

    try {
        const results = await scraperFn(query, location);
        console.log(`✓ Found: ${results.length} items`);

        if (results.length > 0) {
            console.log('\nFirst 3 products:');
            results.slice(0, 3).forEach((p, i) => {
                console.log(`\n${i + 1}. ${p.name}`);
                console.log(`   Price: ₹${p.price}`);
                console.log(`   Unit: ${p.unit || 'N/A'}`);
                console.log(`   Platform: ${p.platform}`);
            });
        } else {
            console.log('⚠ No products found - check selectors or anti-bot detection');
        }
    } catch (e) {
        console.error(`✗ Error:`, e.message);
    }
}

async function runTests() {
    console.log('\n🔍 SCRAPER ACCURACY TEST');
    console.log(`Query: "${query}"`);
    console.log(`Location: ${location.city}, ${location.pincode}\n`);

    await testPlatform('Blinkit', scrapeBlinkit);
    await testPlatform('Zepto', scrapeZepto);

    console.log('\n' + '='.repeat(50));
    console.log('TEST COMPLETE');
    console.log('='.repeat(50));
}

runTests();
