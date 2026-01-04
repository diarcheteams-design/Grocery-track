from typing import Dict, List
from difflib import SequenceMatcher
import re
import math # Import math for abs

class DataProcessor:
    """Process and normalize scraped data"""
    
    def __init__(self):
        self.brand_aliases = {
            'Amul': ['amul', 'AMUL'],
            'Nandini': ['nandini', 'NANDINI'],
            'Mother Dairy': ['mother dairy', 'motherdairy', 'MD'],
            'Heritage': ['heritage', 'HERITAGE'],
            'Britannia': ['britannia', 'BRITANNIA'],
            'Parle': ['parle', 'PARLE'],
            'Nestle': ['nestle', 'NESTLE'],
            'Tata': ['tata', 'TATA'],
            'ITC': ['itc', 'ITC'],
            'Patanjali': ['patanjali', 'PATANJALI'],
            'Haldiram': ['haldiram', 'HALDIRAM'],
            'Bingo': ['bingo', 'BINGO'],
            'Lays': ['lays', 'LAYS'],
            'Coca Cola': ['coca cola', 'coke', 'coca-cola'],
            'Pepsi': ['pepsi', 'PEPSI'],
            # Add more aliases
        }
        self.common_keywords = set([
            'milk', 'bread', 'eggs', 'rice', 'sugar', 'salt', 'oil', 'atta', 'flour',
            'ghee', 'butter', 'cheese', 'yogurt', 'paneer', 'chicken', 'mutton', 'fish',
            'apple', 'banana', 'orange', 'grape', 'mango', 'potato', 'onion', 'tomato',
            'ginger', 'garlic', 'chilli', 'powder', 'spice', 'masala', 'tea', 'coffee',
            'biscuit', 'cookie', 'chocolate', 'snack', 'juice', 'water', 'soda', 'drink',
            'soap', 'shampoo', 'detergent', 'paste', 'brush', 'cream', 'lotion', 'gel',
            'fresh', 'organic', 'premium', 'classic', 'regular', 'original', 'gold', 'full cream',
            'skimmed', 'toned', 'double toned', 'tetra pack', 'pouch', 'bottle', 'can', 'packet',
            'litre', 'liter', 'ml', 'kg', 'g', 'gm', 'gram', 'piece', 'pack', 'box', 'unit'
        ])
    
    def _extract_brand_from_name(self, name: str) -> str:
        """Extract brand from product name using known brands/aliases"""
        name_lower = name.lower()
        for standard_brand, aliases in self.brand_aliases.items():
            if any(alias in name_lower for alias in aliases):
                return standard_brand
        
        # Fallback: first word if it looks like a brand
        words = name.split()
        if words and len(words[0]) > 1 and words[0].istitle():
            return words[0]
        return 'Generic'

    def _normalize_quantity(self, quantity_str: str) -> float:
        """Normalize quantity to a common unit (e.g., ml for liquids, grams for solids)"""
        if not quantity_str:
            return 0.0

        quantity_str = quantity_str.lower().replace(' ', '')
        
        # Extract number
        num_match = re.search(r'(\d+(\.\d+)?)', quantity_str)
        if not num_match:
            return 0.0
        
        value = float(num_match.group(1))
        
        if 'ml' in quantity_str:
            return value
        elif 'l' in quantity_str or 'litre' in quantity_str or 'liter' in quantity_str:
            return value * 1000 # Convert L to ml
        elif 'g' in quantity_str or 'gm' in quantity_str or 'gram' in quantity_str:
            return value
        elif 'kg' in quantity_str:
            return value * 1000 # Convert kg to g
        elif 'pc' in quantity_str or 'piece' in quantity_str:
            return value # Treat pieces as a unit
        
        return value # Return as is if unit not recognized
    
    def _extract_keywords(self, name: str) -> List[str]:
        """Extract relevant keywords from product name"""
        name_lower = name.lower()
        words = re.findall(r'\b\w+\b', name_lower)
        return [word for word in words if word in self.common_keywords]

    def extract_attributes(self, product_name: str) -> Dict:
        """Extract brand, quantity, and keywords from a product name"""
        brand = self._extract_brand_from_name(product_name)
        
        # Extract quantity with regex
        quantity_match = re.search(r'(\d+(?:\.\d+)?)\s*(ml|l|litre|liter|kg|g|gm|gram|pc|piece|pack|box|bottle|can|unit)s?', product_name, re.IGNORECASE)
        quantity_str = quantity_match.group(0) if quantity_match else ''
        normalized_quantity = self._normalize_quantity(quantity_str)
        
        keywords = self._extract_keywords(product_name)
        
        return {
            'brand': brand,
            'quantity': normalized_quantity,
            'keywords': keywords,
            'original_name': product_name
        }

    def calculate_similarity(self, product1: Dict, product2: Dict) -> float:
        """Calculate similarity score between two products"""
        score = 0
        
        # Brand match (40 points)
        if product1['brand'] == product2['brand'] and product1['brand'] != 'Generic':
            score += 40
        
        # Quantity match (30 points)
        # Allow a small tolerance for quantity differences (e.g., 50ml or 50g)
        if product1['quantity'] > 0 and product2['quantity'] > 0:
            if product1['quantity'] == product2['quantity']:
                score += 30
            elif abs(product1['quantity'] - product2['quantity']) <= 50: # 50ml or 50g tolerance
                score += 20
        
        # Keyword overlap (30 points)
        common_keywords = set(product1['keywords']).intersection(product2['keywords'])
        max_keywords = max(len(product1['keywords']), len(product2['keywords']))
        if max_keywords > 0:
            score += (len(common_keywords) / max_keywords) * 30
        
        return score / 100 # Return as percentage
    
    def normalize_product_name(self, name: str) -> str:
        """Standardize product names for matching"""
        # Remove extra spaces
        name = re.sub(r'\s+', ' ', name.strip())
        
        # Remove common units and measurements for comparison
        name = re.sub(r'\s*\d+\s*(ml|l|kg|g|gm|pack|box|bottle|can|unit)s?\s*', ' ', name, flags=re.IGNORECASE)
        
        # Remove common descriptors
        name = re.sub(r'\s*(fresh|organic|premium|classic|regular|original|large|small|medium)\s*', ' ', name, flags=re.IGNORECASE)
        
        # Lowercase and remove extra spaces
        name = re.sub(r'\s+', ' ', name.lower()).strip()
        
        return name
    
    def normalize_brand(self, brand: str) -> str:
        """Standardize brand names"""
        brand_lower = brand.lower()
        
        for standard_brand, aliases in self.brand_aliases.items():
            if any(alias.lower() == brand_lower for alias in aliases):
                return standard_brand
        
        return brand.title()
    
    def match_products_across_platforms(self, all_scraped_products: List[Dict]) -> List[Dict]:
        """
        Match same products across platforms using fuzzy matching and grouping.
        Returns grouped products.
        """
        # Flatten all products and extract attributes
        all_products_with_attrs = []
        for product in all_scraped_products:
            attrs = self.extract_attributes(product.get('name', ''))
            all_products_with_attrs.append({**product, **attrs})
        
        # Stage 3: Grouping Products
        groups = []
        
        for product in all_products_with_attrs:
            match_found = False
            for existing_group in groups:
                representative = existing_group[0]
                similarity = self.calculate_similarity(product, representative)
                
                if similarity >= 0.70: # 70% threshold
                    existing_group.append(product)
                    match_found = True
                    break
            
            if not match_found:
                groups.append([product]) # Create new group
        
        # Format the grouped products
        formatted_groups = []
        for group in groups:
            # Determine a canonical name and brand for the group
            # For simplicity, use the name and brand of the first product in the group as canonical
            canonical_name = group[0]['original_name']
            canonical_brand = group[0]['brand']
            
            formatted_groups.append({
                'brand': canonical_brand,
                'name': canonical_name,
                'products': group
            })
        
        return formatted_groups
    
    def calculate_best_price(self, products: List[Dict]) -> Dict:
        """Find best price from matched products"""
        available_products = [p for p in products if p.get('available', True)]
        
        if not available_products:
            return None
        
        best = min(available_products, key=lambda x: x['price'])
        
        return {
            'price': best['price'],
            'platform': best['platform'],
            'dark_store': best.get('dark_store'),
            'distance_km': best.get('distance_km')
        }
    
    def validate_price(self, price: float, product_name: str = "") -> bool:
        """
        Validate price is within reasonable range
        """
        # Basic sanity checks
        if price <= 0 or price > 50000:  # Upper limit of ₹50,000
            return False
        
        # Category-based validation (expand this)
        name_lower = product_name.lower()
        
        # Common products with typical price ranges
        if 'milk' in name_lower:
            if price < 10 or price > 100:  # ₹10-100 for milk
                return False
        elif 'onion' in name_lower:
            if price < 5 or price > 200:  # ₹5-200 for onions
                return False
        elif 'potato' in name_lower:
            if price < 5 or price > 100:  # ₹5-100 for potatoes
                return False
        elif 'rice' in name_lower:
            if price < 20 or price > 200:  # ₹20-200 for rice
                return False
        elif 'sugar' in name_lower or 'salt' in name_lower:
            if price < 10 or price > 100:  # ₹10-100 for sugar/salt
                return False
        
        return True

# Global instance
data_processor = DataProcessor()