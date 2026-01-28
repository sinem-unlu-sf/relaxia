"""
Flask server for Relaxia Frame Integration
Provides API endpoints for web UI to communicate with Frame device
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import asyncio
import threading
from frame_sdk import Frame
from frame_sdk.display import PaletteColors
import os
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
import io
import pytesseract
import re

app = Flask(__name__, static_folder='../public')
CORS(app)

# Color mapping from hex to closest PaletteColor
def hex_to_palette_color(hex_color):
    """Convert hex color to closest Frame PaletteColor"""
    # Remove # if present
    hex_color = hex_color.lstrip('#')
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    
    # Frame palette colors with their RGB values
    palette = {
        PaletteColors.WHITE: (255, 255, 255),
        PaletteColors.GRAY: (157, 157, 157),
        PaletteColors.RED: (190, 38, 51),
        PaletteColors.PINK: (224, 111, 139),
        PaletteColors.DARKBROWN: (73, 60, 43),
        PaletteColors.BROWN: (164, 100, 34),
        PaletteColors.ORANGE: (235, 137, 49),
        PaletteColors.YELLOW: (247, 226, 107),
        PaletteColors.DARKGREEN: (47, 72, 78),
        PaletteColors.GREEN: (68, 137, 26),
        PaletteColors.LIGHTGREEN: (163, 206, 39),
        PaletteColors.NIGHTBLUE: (27, 38, 50),
        PaletteColors.SEABLUE: (0, 87, 132),
        PaletteColors.SKYBLUE: (49, 162, 242),
        PaletteColors.CLOUDBLUE: (178, 220, 239),
    }
    
    # Find closest color by Euclidean distance
    min_distance = float('inf')
    closest_color = PaletteColors.WHITE
    
    for color, (pr, pg, pb) in palette.items():
        distance = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
        if distance < min_distance:
            min_distance = distance
            closest_color = color
    
    return closest_color

# Global Frame instance
frame_device = None
frame_connected = False

# Dedicated event loop for Frame operations (runs in its own thread)
frame_loop = None
frame_loop_thread = None

def start_frame_loop():
    """Start the dedicated event loop for Frame in a background thread"""
    global frame_loop
    frame_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(frame_loop)
    frame_loop.run_forever()

def run_in_frame_loop(coro):
    """Run a coroutine in the Frame's dedicated event loop"""
    global frame_loop
    if frame_loop is None:
        return None
    future = asyncio.run_coroutine_threadsafe(coro, frame_loop)
    return future.result(timeout=30)  # 30 second timeout

async def init_frame():
    """Initialize Frame connection"""
    global frame_device, frame_connected
    try:
        frame_device = Frame()
        await frame_device.ensure_connected()
        frame_connected = True
        print("✓ Frame connected")
        return True
    except Exception as e:
        print(f"Frame connection failed: {e}")
        frame_connected = False
        return False

@app.route('/')
def index():
    """Serve the main HTML file"""
    return send_from_directory('../public', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    """Serve static files"""
    return send_from_directory('../public', path)

@app.route('/status')
def status():
    """Check Frame connection status"""
    return jsonify({
        'connected': frame_connected,
        'frame_available': frame_device is not None,
        'status': 'ready' if frame_connected else 'disconnected'
    })

@app.route('/send-to-frame', methods=['POST'])
def send_to_frame():
    """Send text to Frame display"""
    data = request.json
    text = data.get('text', '')
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    print(f"Sending to Frame: {text[:50]}...")
    
    async def send():
        global frame_device, frame_connected
        
        if not frame_connected:
            # Try to reconnect
            await init_frame()
        
        if frame_device and frame_connected:
            try:
                await frame_device.display.clear()
                await asyncio.sleep(0.1)
                await frame_device.display.show_text(text, align="top_left")
                print("✓ Text displayed on Frame")
                return True
            except Exception as e:
                print(f"Error displaying text: {e}")
                return False
        return False
    
    # Run async function in the Frame's dedicated event loop
    try:
        success = run_in_frame_loop(send())
    except Exception as e:
        print(f"Error in send_to_frame: {e}")
        success = False
    
    if success:
        return jsonify({'status': 'sent', 'text': text})
    else:
        return jsonify({'error': 'Frame not connected'}), 500

@app.route('/capture', methods=['POST'])
def capture():
    """Capture image from Frame camera, run OCR, and display text on Frame"""
    print("Capture requested...")
    
    # Get settings from request
    data = request.json or {}
    settings = {
        'textColor': data.get('textColor', '#FFFFFF'),
        'backgroundColor': data.get('backgroundColor', '#000000'),
        'lineSpacing': data.get('lineSpacing', 1.5),
        'letterSpacing': data.get('letterSpacing', 0.12),
        'fontSize': data.get('fontSize', 18),
    }
    print(f"Settings: {settings}")
    
    async def do_capture():
        global frame_device, frame_connected
        
        if frame_device and frame_connected:
            try:
                # Use take_photo() which returns image data directly
                image_data = await frame_device.camera.take_photo()
                print(f"✓ Image captured: {len(image_data)} bytes")
                return image_data
            except Exception as e:
                print(f"Error capturing image: {e}")
                import traceback
                traceback.print_exc()
                return None
        else:
            print("Frame not connected")
            return None
    
    async def display_text_styled(text, settings):
        global frame_device, frame_connected
        
        if frame_device and frame_connected:
            try:
                # Get text color from settings
                text_color = hex_to_palette_color(settings.get('textColor', '#FFFFFF'))
                
                # Apply spacing settings
                # letterSpacing in the UI is like 0.12 em, convert to pixels (base ~4px)
                letter_spacing_em = settings.get('letterSpacing', 0.12)
                char_spacing = max(1, int(4 + letter_spacing_em * 30))  # Scale to pixels
                
                # lineSpacing in UI is like 1.5, convert to pixels (base 60px)
                line_spacing = settings.get('lineSpacing', 1.5)
                line_height = int(60 * line_spacing / 1.5)  # Scale relative to default
                
                print(f"Applying: text_color={text_color.name}, char_spacing={char_spacing}, line_height={line_height}")
                
                # Set display properties
                frame_device.display.char_spacing = char_spacing
                frame_device.display.line_height = line_height
                
                # Clear display properly (transparent/black background)
                # Use run_lua to clear without the white flash
                await frame_device.run_lua("frame.display.text(' ',1,1);frame.display.show()")
                await asyncio.sleep(0.05)
                
                # Truncate text if too long for Frame display
                display_text = text[:500] if len(text) > 500 else text
                
                # Display text with color (transparent background - just text)
                await frame_device.display.write_text(display_text, x=10, y=10, color=text_color)
                await frame_device.display.show()
                
                print(f"✓ Text displayed on Frame with color {text_color.name}: {display_text[:50]}...")
                return True
            except Exception as e:
                print(f"Error displaying text: {e}")
                import traceback
                traceback.print_exc()
                return False
        return False
    
    # Run async function in the Frame's dedicated event loop
    try:
        image_data = run_in_frame_loop(do_capture())
    except Exception as e:
        print(f"Error in capture: {e}")
        import traceback
        traceback.print_exc()
        image_data = None
    
    if not image_data:
        return jsonify({'error': 'Capture failed'}), 500
    
    # Run OCR on captured image
    try:
        text = process_ocr(image_data)
        print(f"✓ OCR result: {text[:100] if text else 'No text found'}...")
    except Exception as e:
        print(f"Error in OCR: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'OCR failed: {str(e)}'}), 500
    
    if not text or len(text.strip()) < 3:
        # Display message on Frame that no text was found
        run_in_frame_loop(display_text_styled("No text detected. Try again with clearer text.", settings))
        return jsonify({'error': 'No text detected in image', 'status': 'no_text'}), 200
    
    # Display the OCR text on Frame
    try:
        success = run_in_frame_loop(display_text_styled(text, settings))
        if success:
            return jsonify({
                'status': 'success',
                'message': 'Text displayed on Frame!',
                'text': text,
                'size': len(image_data)
            })
        else:
            return jsonify({'error': 'Failed to display on Frame'}), 500
    except Exception as e:
        print(f"Error displaying: {e}")
        return jsonify({'error': f'Display failed: {str(e)}'}), 500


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


def process_ocr(image_data):
    """Process image data with OCR and return extracted text"""
    # Open image from bytes
    image = Image.open(io.BytesIO(image_data))
    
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
        except Exception as e:
            print(f"OCR config {config} failed: {e}")
            continue
    
    # If no good result, try simpler preprocessing
    if not best_text or len(best_text) < 10:
        simple_image = original.convert('L')
        simple_image = ImageOps.autocontrast(simple_image)
        width, height = simple_image.size
        simple_image = simple_image.resize((width * 3, height * 3), Image.LANCZOS)
        best_text = pytesseract.image_to_string(simple_image, config=r'--oem 3 --psm 3', lang='eng')
        best_text = clean_ocr_text(best_text)
    
    return best_text

def main():
    """Main entry point"""
    global frame_loop_thread
    
    print("Starting Relaxia Frame Server...")
    
    # Start the dedicated Frame event loop in a background thread
    frame_loop_thread = threading.Thread(target=start_frame_loop, daemon=True)
    frame_loop_thread.start()
    
    # Wait a moment for the loop to start
    import time
    time.sleep(0.1)
    
    # Initialize Frame connection in the dedicated loop
    run_in_frame_loop(init_frame())
    
    # Start Flask server (disable debug to prevent auto-reload disconnecting Frame)
    print("Server starting on http://localhost:5001")
    app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False)

if __name__ == '__main__':
    main()
