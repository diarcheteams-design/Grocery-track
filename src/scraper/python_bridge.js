const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

/**
 * Runs a Scrapy spider and returns the scraped data.
 * @param {string} spiderName - Name of the spider (e.g., 'zepto', 'blinkit')
 * @param {string} query - Search query
 * @returns {Promise<Array>} - List of products
 */
async function scrapeWithScrapy(spiderName, query) {
    return new Promise((resolve, reject) => {
        const scrapyDir = path.join(__dirname, '../../scrapy_project');
        const outputFile = path.join(scrapyDir, `${spiderName}_${Date.now()}.json`);
        const pythonPath = '/Users/dhruvgautam/Downloads/fresh-picks-pantry-main/.venv/bin/python3';

        console.log(`[Python Bridge] Running scrapy spider: ${spiderName} for query: ${query}`);

        // Command: python3 -m scrapy crawl <spider> -a query=<query> -O <output.json>
        const scrapyProcess = spawn(pythonPath, [
            '-m', 'scrapy',
            'crawl',
            spiderName,
            '-a', `query=${query}`,
            '-O', outputFile
        ], {
            cwd: scrapyDir,
            env: { ...process.env, PYTHONUNBUFFERED: '1' }
        });

        let errorLog = '';

        scrapyProcess.stderr.on('data', (data) => {
            errorLog += data.toString();
        });

        scrapyProcess.on('close', (code) => {
            if (code !== 0) {
                console.error(`[Python Bridge] Scrapy process exited with code ${code}`);
                console.error(`[Python Bridge] Error Log: ${errorLog.substring(errorLog.length - 1000)}`);
                return resolve([]);
            }

            try {
                if (fs.existsSync(outputFile)) {
                    const content = fs.readFileSync(outputFile, 'utf8');
                    const data = JSON.parse(content || '[]');
                    // Clean up
                    fs.unlinkSync(outputFile);

                    // Normalize results (Scrapy items have 'name')
                    const normalized = data.map(item => ({
                        platform: spiderName,
                        name: item.name || item.title,
                        price: parseFloat(item.price) || 0,
                        originalPrice: parseFloat(item.original_price || item.mrp || item.price) || 0,
                        unit: item.unit || "",
                        image: item.image || item.image_url,
                        url: item.url,
                        available: true
                    }));

                    console.log(`[Python Bridge] Scrapy ${spiderName} yielded ${normalized.length} products`);
                    resolve(normalized);
                } else {
                    console.log(`[Python Bridge] Output file not found for ${spiderName}`);
                    resolve([]);
                }
            } catch (err) {
                console.error(`[Python Bridge] Error parsing Scrapy output:`, err.message);
                resolve([]);
            }
        });
    });
}

module.exports = { scrapeWithScrapy };
