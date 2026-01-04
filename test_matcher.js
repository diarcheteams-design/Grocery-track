const { matchProducts } = require('./src/utils/productMatcher');

const mockProducts = [
    {
        platform: 'blinkit',
        name: 'Amul Taaza Toned Fresh Milk (Pouch)',
        price: 27,
        unit: '500 ml',
        image: 'img1.jpg'
    },
    {
        platform: 'zepto',
        name: 'Amul Moti Toned Milk (90 Days Shelf Life)',
        price: 30,
        unit: '500 ml',
        image: 'img2.jpg'
    },
    {
        platform: 'blinkit',
        name: 'Fortune Sun Lite Refined Sunflower Oil (1L Pack)',
        price: 150,
        unit: '1 L',
        image: 'img3.jpg'
    },
    {
        platform: 'insta',
        name: 'Fortune Sun Lite Refined Oil', // Missing qty in name sometimes
        price: 155,
        unit: '1L',
        image: 'img4.jpg'
    }
];

console.log("Testing grouping...");
const groups = matchProducts(mockProducts);

groups.forEach((g, i) => {
    console.log(`Group ${i + 1}: ${g.displayName} (${g.baseName})`);
    Object.keys(g.variants).forEach(v => {
        console.log(`  Variant ${v}:`);
        g.variants[v].forEach(p => {
            console.log(`    - ${p.platform}: ${p.name} @ ${p.price}`);
        });
    });
});
