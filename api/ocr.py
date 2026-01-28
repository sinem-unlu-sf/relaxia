from http.server import BaseHTTPRequestHandler
import json
import base64
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
import io
import pytesseract
import re

def clean_ocr_text(text):
    """Clean up OCR output text"""
    if not text:
        return ""
    
    # Remove excessive whitespace
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Remove lines that are mostly non-alphabetic (likely noise)
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            cleaned_lines.append('')
            continue
        # Count alphabetic characters
        alpha_count = sum(1 for c in line if c.isalpha())
        if len(line) > 0 and alpha_count / len(line) > 0.3:
            cleaned_lines.append(line)
    
    # Remove excessive blank lines
    result = '\n'.join(cleaned_lines)
    result = re.sub(r'\n{3,}', '\n\n', result)
    
    return result.strip()

def preprocess_image(image):
    """Preprocess image for better OCR accuracy"""
    # Convert to RGB if needed
    if image.mode not in ('RGB', 'L'):
        image = image.convert('RGB')
    
    # Resize for better OCR (optimal around 300 DPI equivalent)
    width, height = image.size
    scale_factor = max(2, min(4, 2000 / max(width, height)))
    new_width = int(width * scale_factor)
    new_height = int(height * scale_factor)
    image = image.resize((new_width, new_height), Image.LANCZOS)
    
    # Convert to grayscale
    if image.mode != 'L':
        image = image.convert('L')
    
    # Enhance contrast
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(1.5)
    
    # Sharpen to make text edges clearer
    image = image.filter(ImageFilter.SHARPEN)
    
    # Denoise while preserving edges
    image = image.filter(ImageFilter.MedianFilter(size=3))
    
    # Auto contrast
    image = ImageOps.autocontrast(image, cutoff=2)
    
    return image

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            # Decode base64 image
            image_data = data.get('image', '')
            if ',' in image_data:
                image_data = image_data.split(',')[1]
            
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            
            # Save original for potential retry
            original = image.copy()
            
            # Preprocess image for better OCR accuracy
            image = preprocess_image(image)
            
            # Try multiple PSM modes and pick the best result
            configs = [
                r'--oem 3 --psm 6',   # Uniform block of text
                r'--oem 3 --psm 3',   # Fully automatic page segmentation
                r'--oem 3 --psm 11',  # Sparse text
            ]
            
            best_text = ""
            best_score = 0
            
            for config in configs:
                try:
                    # Get text with confidence data
                    ocr_data = pytesseract.image_to_data(image, config=config, lang='eng', output_type=pytesseract.Output.DICT)
                    
                    # Calculate average confidence for non-empty text
                    confidences = [int(c) for c, t in zip(ocr_data['conf'], ocr_data['text']) if t.strip() and int(c) > 0]
                    avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                    
                    text = pytesseract.image_to_string(image, config=config, lang='eng')
                    text = clean_ocr_text(text)
                    
                    # Score based on confidence and text length
                    score = avg_confidence * (1 + len(text) / 100)
                    
                    if score > best_score and len(text) > 10:
                        best_score = score
                        best_text = text
                except Exception:
                    continue
            
            # If no good result, try simpler preprocessing
            if not best_text or len(best_text) < 10:
                simple_image = original.convert('L')
                simple_image = ImageOps.autocontrast(simple_image)
                width, height = simple_image.size
                simple_image = simple_image.resize((width * 3, height * 3), Image.LANCZOS)
                best_text = pytesseract.image_to_string(simple_image, config=r'--oem 3 --psm 3', lang='eng')
                best_text = clean_ocr_text(best_text)
            
            # Send response
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                'text': best_text,
                'success': True
            }
            
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                'error': str(e),
                'success': False
            }
            
            self.wfile.write(json.dumps(response).encode())
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
