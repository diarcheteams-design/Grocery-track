
const { spawn } = require('child_process');
const path = require('path');

async function scrapeMobile(platform, query) {
    return new Promise((resolve) => {
        // Decide which script to use. Default to mobile (emulator) as requested.
        const useDesktop = false;
        const scriptName = useDesktop ? 'chrome_scraper.py' : 'mobile_scraper.py';

        console.log(`[Bridge] Launching ${scriptName} for ${platform}...`);

        const scriptPath = path.join(__dirname, `../../scripts/${scriptName}`);
        const pythonProcess = spawn('python3', [scriptPath, platform, query]);

        let results = [];
        let errorOutput = '';

        pythonProcess.stdout.on('data', (data) => {
            const lines = data.toString().split('\n');
            for (let line of lines) {
                if (!line.trim()) continue;

                try {
                    const capture = JSON.parse(line);
                    if (capture.data) {
                        const platformResults = parseMobileResponse(platform, capture.data);
                        if (platformResults.length > 0) {
                            results = platformResults;
                            console.log(`[Bridge] Found ${results.length} products on ${platform}`);
                            pythonProcess.kill();
                        }
                    }
                } catch (e) {
                    // Not JSON (debug logs)
                }
            }
        });

        pythonProcess.stderr.on('data', (data) => {
            errorOutput += data.toString();
        });

        pythonProcess.on('close', (code) => {
            if (results.length === 0 && code !== 0) {
                console.error(`[Bridge] Process exited with code ${code}. Errors: ${errorOutput}`);
            }
            resolve(results);
        });
    });
}

/**
 * Platform Specific Parsers for Mobile JSON
 */
function parseMobileResponse(platform, data) {
    const products = [];

    if (platform === 'instamart') {
        // Swiggy Instamart Mobile Response Structure
        const widgets = data.data?.widgets || [];
        widgets.forEach(w => {
            if (w.data) {
                w.data.forEach(item => {
                    const node = item.node || item;
                    if (node.name) {
                        products.push({
                            name: node.name,
                            price: (node.price || node.mrp) / 100,
                            image: node.image_id ? `https://instamart-media-assets.swiggy.com/swiggy/image/upload/fl_lossy,f_auto,q_auto,h_600/${node.image_id}` : '',
                            method: 'Mobile App',
                            platform: 'instamart'
                        });
                    }
                });
            }
        });
    } else if (platform === 'bigbasket') {
        // BigBasket Mobile Response Structure
        const items = data.tab_info?.[0]?.product_info?.products || [];
        items.forEach(p => {
            products.push({
                name: p.p_desc,
                price: parseFloat(p.sp),
                image: p.p_img_url,
                method: 'Mobile App',
                platform: 'bigbasket'
            });
        });
    }

    return products.slice(0, 15);
}

module.exports = { scrapeMobile };
