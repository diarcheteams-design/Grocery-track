const { scrapeWithStealth } = require('./universal_stealth');

(async () => {
    console.log('--- Testing Zepto ---');
    const zeptoResults = await scrapeWithStealth('zepto', 'https://zeptonow.com/search?query=milk');
    console.log('Zepto Results:', zeptoResults.length);
    if (zeptoResults.length > 0) console.log(zeptoResults[0]);

    console.log('\n--- Testing Instamart ---');
    const instaResults = await scrapeWithStealth('instamart', 'https://www.swiggy.com/instamart/search?custom_back=true&query=milk');
    console.log('Instamart Results:', instaResults.length);
    if (instaResults.length > 0) console.log(instaResults[0]);
})();
