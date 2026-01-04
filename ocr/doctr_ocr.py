from doctr.models import ocr_predictor
from doctr.io import DocumentFile
import io
from PIL import Image
import numpy as np
from typing import List, Dict, Tuple
import re

class DoctrOCR:
    def __init__(self):
        """Initialize the Doctr OCR model"""
        self.model = ocr_predictor(pretrained=True)
    
    def extract_text_from_image(self, image_path: str) -> str:
        """Extract text from an image file"""
        try:
            # Load document and extract text
            doc = DocumentFile.from_images(image_path)
            result = self.model(doc)
            text = result.render()
            return text
        except Exception as e:
            print(f"Error extracting text from image: {e}")
            return ""
    
    def extract_text_from_bytes(self, image_bytes: bytes) -> str:
        """Extract text from image bytes (for API uploads)"""
        try:
            # Convert bytes to PIL Image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convert PIL image to numpy array for Doctr
            img_array = np.array(image)
            
            # For single image, wrap in list
            if len(img_array.shape) == 3:  # RGB image
                doc = [img_array]
            else:
                doc = [img_array]
            
            # Perform OCR
            result = self.model(doc)
            text = result.render()
            return text
        except Exception as e:
            print(f"Error extracting text from image bytes: {e}")
            return ""
    
    def extract_products_from_text(self, text: str) -> List[Dict[str, any]]:
        """Extract product information from OCR text"""
        products = []
        
        # Split text into lines
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            # Look for price indicators (numbers with currency symbols or decimal points)
            price_matches = re.findall(r'[₹$€£]\s*(\d+(?:\.\d{2})?)|(\d+(?:\.\d{2})?)\s*[₹$€£]', line, re.IGNORECASE)
            number_matches = re.findall(r'\b\d+\.\d{2}\b', line)  # Look for decimal numbers
            
            # Combine price matches
            all_prices = []
            for match in price_matches:
                all_prices.extend([m for m in match if m])
            all_prices.extend(number_matches)
            
            if all_prices:
                # Extract potential product name (text before price)
                # Remove price numbers to isolate product name
                cleaned_line = line
                for price in all_prices:
                    cleaned_line = re.sub(r'[₹$€£]\s*' + re.escape(price), '', cleaned_line, flags=re.IGNORECASE)
                    cleaned_line = re.sub(re.escape(price) + r'\s*[₹$€£]', '', cleaned_line, flags=re.IGNORECASE)
                
                # Clean up extra whitespace and common noise
                product_name = cleaned_line.strip()
                product_name = re.sub(r'\s+', ' ', product_name)  # Normalize whitespace
                product_name = re.sub(r'^[^\w\s]+|[^\w\s]+$', '', product_name)  # Remove leading/trailing symbols
                
                if product_name and len(product_name) > 2:  # Valid product name
                    for price_str in all_prices:
                        try:
                            price = float(price_str)
                            product = {
                                'name': product_name,
                                'price': price,
                                'ocr_confidence': 0.8,  # Default confidence
                                'extracted_from_line': line.strip()
                            }
                            products.append(product)
                        except ValueError:
                            continue
        
        return products
    
    def extract_prices_from_text(self, text: str) -> List[float]:
        """Extract just prices from OCR text"""
        prices = []
        
        # Look for price patterns
        patterns = [
            r'[₹$€£]\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',  # Currency symbol followed by amount
            r'(\d+(?:,\d{3})*(?:\.\d{2})?)\s*[₹$€£]',  # Amount followed by currency symbol
            r'\b(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\b',  # Standalone decimal numbers
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    # Remove commas for proper float conversion
                    clean_match = match.replace(',', '')
                    price = float(clean_match)
                    if price > 0 and price < 100000:  # Reasonable price range
                        prices.append(price)
                except ValueError:
                    continue
        
        return prices

# Global instance
ocr_instance = DoctrOCR()

def get_ocr_instance():
    """Get the OCR instance"""
    return ocr_instance