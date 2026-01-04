
const { scrapeQuickCompare } = require('./src/scrapers/quickcompare_scraper');

(async () => {
    console.log("Testing QuickCompare Scraper standalone...");
    const result = await scrapeQuickCompare('milk', { city: 'Bangalore' });

    if (result.success) {
        console.log("Success! Found products:");
        console.log(JSON.stringify(result.data.slice(0, 3), null, 2));
    } else {
        console.error("Failed:", result.error);
    }
})();
