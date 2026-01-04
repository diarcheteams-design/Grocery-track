from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from PIL import Image
import io
import json

# Import the OCR functionality
from doctr.models import ocr_predictor
from doctr.io import DocumentFile

app = FastAPI(title="Fresh Picks Pantry - OCR API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Fresh Picks Pantry OCR API is running!"}

@app.post("/api/ocr/extract")
async def extract_text_from_image(file: UploadFile = File(...)):
    """
    Extract text from an uploaded image using python-doctr
    """
    try:
        # Read image file
        contents = await file.read()
        
        # Convert to PIL Image
        image = Image.open(io.BytesIO(contents))
        
        # Convert to numpy array (Doctr format)
        img_array = np.array(image)
        
        # Initialize OCR model
        model = ocr_predictor(pretrained=True)
        
        # Perform OCR
        if len(img_array.shape) == 3:  # Color image
            result = model([img_array])
        else:  # Grayscale
            result = model([img_array])
        
        # Extract text
        extracted_text = result.render()
        
        # Also return detailed information
        pages = result.pages
        all_words = []
        
        for page in pages:
            for block in page.blocks:
                for line in block.lines:
                    for word in line.words:
                        all_words.append({
                            'text': word.value,
                            'confidence': float(word.confidence),
                            'bbox': word.geometry
                        })
        
        return {
            "extracted_text": extracted_text,
            "words": all_words,
            "word_count": len(all_words),
            "status": "success"
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "status": "error"
        }

@app.post("/api/ocr/extract-products")
async def extract_products_from_image(file: UploadFile = File(...)):
    """
    Extract product names and prices from a receipt/image using OCR
    """
    try:
        # Read image file
        contents = await file.read()
        
        # Convert to PIL Image
        image = Image.open(io.BytesIO(contents))
        
        # Convert to numpy array (Doctr format)
        img_array = np.array(image)
        
        # Initialize OCR model
        model = ocr_predictor(pretrained=True)
        
        # Perform OCR
        if len(img_array.shape) == 3:  # Color image
            result = model([img_array])
        else:  # Grayscale
            result = model([img_array])
        
        # Extract text
        extracted_text = result.render()
        
        # Simple product/price extraction (could be enhanced with ML)
        import re
        
        # Extract potential product-price pairs
        lines = extracted_text.split('\n')
        products = []
        
        for line in lines:
            # Look for lines that might contain products and prices
            # This is a basic heuristic - in practice, you'd use more sophisticated NLP
            price_match = re.search(r'(\d+\.?\d*)', line)
            if price_match and len(line) > 5:  # At least 5 chars to avoid single digits
                # Try to extract product name (everything before price)
                price_pos = line.find(price_match.group())
                product_part = line[:price_pos].strip()
                
                if len(product_part) > 2:  # Meaningful product name
                    products.append({
                        'product': product_part,
                        'price': float(price_match.group()),
                        'raw_line': line.strip()
                    })
        
        return {
            "products": products,
            "extracted_text": extracted_text,
            "total_products": len(products),
            "status": "success"
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "status": "error"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)  # Different port for OCR API