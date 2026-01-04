const { scrapeWithStealth } = require('./universal_stealth');

(async () => {
    const query = 'milk';

    // Test Zepto (known to block ScrapingAnt with 409/423)
    console.log('Testing Stealth Scraper on Zepto...');
    const zeptoUrl = `https://zeptonow.com/search?query=${query}`;
    const zeptoResults = await scrapeWithStealth('zepto', zeptoUrl);

    console.log(`\nZepto Results: ${zeptoResults.length}`);
    zeptoResults.forEach(p => console.log(`- ${p.name} (${p.price})`));

    // Test Instamart
    console.log('\nTesting Stealth Scraper on Instamart...');
    const instamartUrl = `https://www.swiggy.com/instamart/search?custom_back=true&query=${query}`;
    const instamartResults = await scrapeWithStealth('instamart', instamartUrl);

    console.log(`\nInstamart Results: ${instamartResults.length}`);
    instamartResults.forEach(p => console.log(`- ${p.name} (${p.price})`));

})();
