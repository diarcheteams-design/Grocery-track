const axios = require('axios');
const fs = require('fs');

const SCRAPINGANT_API_KEY = '749b046e3b0d4dc9a5569ce6f039f75b';
const SCRAPINGANT_API_URL = 'https://api.scrapingant.com/v2/general';

async function debugScrape() {
    const targetUrl = 'https://blinkit.com/s/?q=milk';
    console.log(`Fetching ${targetUrl} via ScrapingAnt...`);

    try {
        const response = await axios.get(SCRAPINGANT_API_URL, {
            params: {
                'x-api-key': SCRAPINGANT_API_KEY,
                'url': targetUrl,
                'browser': true,
                'proxy_country': 'IN' // Request India proxy explicitly
            }
        });

        console.log("Response received. Status:", response.status);
        fs.writeFileSync('blinkit_debug.html', response.data);
        console.log("HTML saved to blinkit_debug.html");

    } catch (error) {
        console.error("Error:", error.message);
        if (error.response) {
            console.error("Data:", error.response.data);
        }
    }
}

debugScrape();
