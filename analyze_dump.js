const cheerio = require('cheerio');
const fs = require('fs');
const path = require('path');

const html = fs.readFileSync(path.join(__dirname, 'scrapy_project/blinkit_debug.html'), 'utf8');
const $ = cheerio.load(html);

console.log(`Analyzing price element structure...`);

$('.tw-flex.tw-items-center.tw-justify-between:contains("₹")').slice(0, 3).each((i, el) => {
    console.log(`\n--- Card ${i} ---`);
    let parent = $(el).parent().parent().parent(); // The Depth 3 container
    console.log(`Container Class: ${parent.attr('class')}`);

    // Find all text
    console.log(`All Text: ${parent.text().replace(/\s+/g, ' ').trim()}`);

    // Find images
    parent.find('img').each((j, img) => {
        console.log(`  Img ${j}: src=${$(img).attr('src')?.substring(0, 60)}, alt="${$(img).attr('alt')}"`);
    });

    // Try to find the name (it's often a div with specific line-clamp classes)
    parent.find('div, p, span').each((j, e) => {
        const t = $(e).text().trim();
        if (t.length > 5 && !t.includes('₹') && !t.includes('ADD')) {
            console.log(`  Potential Name ${j}: "${t}" (Class: ${$(e).attr('class')})`);
        }
    });
});
