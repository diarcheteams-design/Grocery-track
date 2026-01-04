from typing import Dict, List
from utils.data_processor import data_processor

def aggregate_results(platform_data: Dict[str, List[Dict]]) -> Dict:
    """
    Aggregate results from all platforms
    """
    # Match products across platforms
    matched_groups = data_processor.match_products_across_platforms(platform_data)
    
    # Format results for frontend
    results = []
    
    for group in matched_groups:
        products = group['products']
        
        # Calculate best price
        best = data_processor.calculate_best_price(products)
        
        if not best:
            continue
        
        # Build price breakdown
        price_breakdown = []
        for product in products:
            if data_processor.validate_price(product['price'], product.get('name', '')):
                price_breakdown.append({
                    'platform': product['platform'],
                    'price': product['price'],
                    'available': product.get('available', True),
                    'dark_store': product.get('dark_store'),
                    'distance_km': product.get('store_distance_km')
                })
        
        # Sort by price
        price_breakdown.sort(key=lambda x: x['price'])
        
        # Add to results
        results.append({
            'brand': group['brand'],
            'name': group['name'],
            'image': products[0].get('image', 'https://via.placeholder.com/150x150'),
            'best_price': best['price'],
            'best_platform': best['platform'],
            'best_store': best.get('dark_store'),
            'all_prices': price_breakdown,
            'available_on': len([p for p in products if p.get('available', True)]),
            'total_platforms': len(set(p['platform'] for p in products))
        })
    
    # Sort by best price
    results.sort(key=lambda x: x['best_price'])
    
    return {
        'total_results': len(results),
        'results': results,
        'timestamp': __import__('datetime').datetime.now().isoformat(),
        'status': 'success'
    }