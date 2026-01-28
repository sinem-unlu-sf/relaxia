"""
Relaxia Frame Server
Local HTTP server that connects to Frame glasses and handles capture requests
Run this before using the web UI
"""

import asyncio
import json
import base64
import io
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
import pytesseract
import textwrap
import numpy as np
import tempfile
import os

# Try to import Frame SDK
try:
    from frame_sdk import Frame
    from frame_sdk.display import PaletteColors
    FRAME_AVAILABLE = True
except ImportError:
    print("⚠️  Frame SDK not installed. Running in simulation mode.")
    FRAME_AVAILABLE = False
    Frame = None


class FrameHandler:
    """Handles Frame operations"""
    
    def __init__(self):
        self.frame = None
        self.connected = False
        self.settings = {
            'fontFamily': 'Arial',
            'fontSize': 18,
            'lineSpacing': 1.5,
            'letterSpacing': 0.12,
            'textColor': '#000000',
            'backgroundColor': '#FFFACD',
        }
        
    async def connect(self):
        """Connect to Frame glasses"""
        if not FRAME_AVAILABLE:
            print("⚠️  Running in simulation mode (Frame SDK not available)")
            self.connected = True
            return True
            
        try:
            print("Connecting to Frame glasses...")
            self.frame = Frame()
            await self.frame.ensure_connected()
            self.connected = True
            print("✓ Connected to Frame")
            return True
        except Exception as e:
            print(f"✗ Failed to connect to Frame: {e}")
            self.connected = False
            return False
            
    async def disconnect(self):
        """Disconnect from Frame"""
        if self.frame and FRAME_AVAILABLE:
            await self.frame.bluetooth.disconnect()
        self.connected = False
        print("✓ Disconnected from Frame")
        
    async def capture_and_process(self, settings):
        """Complete pipeline: capture → OCR → format → display"""
        self.settings = settings
        
        print("\n=== Starting capture cycle ===")
        
        # 1. Capture image
        print("📸 Capturing image...")
        image = await self.capture_image()
        if not image:
            return {'success': False, 'error': 'Failed to capture image'}
        
        # 2. Perform OCR
        print("🔍 Performing OCR...")
        text = await self.perform_ocr(image)
        if not text or not text.strip():
            return {'success': False, 'error': 'No text detected in image'}
        
        print(f"✓ Extracted text: {text[:100]}...")
        
        # 3. Format text
        print("✨ Formatting text...")
        formatted = self.format_text(text)
        
        # 4. Display on Frame
        print("📱 Displaying on Frame...")
        await self.display_text(formatted)
        
        print("=== Cycle complete ===\n")
        
        return {
            'success': True,
            'message': f'Displayed {len(text)} characters',
            'text': text[:200] + ('...' if len(text) > 200 else '')
        }
        
    async def capture_image(self):
        """Capture image from Frame camera"""
        if not FRAME_AVAILABLE:
            # Simulation mode - create a test image with text
            print("⚠️  Simulation: Creating test image")
            img = Image.new('RGB', (640, 400), color='white')
            from PIL import ImageDraw, ImageFont
            draw = ImageDraw.Draw(img)
            draw.text((50, 150), "The quick brown fox\njumps over the lazy dog", fill='black')
            return img
            # Request image capture from Frame
            await self.frame.send(FrameMsg.photo())
            
            # Wait for image data
            print("Waiting for image data...")
            while True:
                data = await self.frame.receive()
                if data is not None and len(data) > 0:
                    # Convert bytes to PIL Image
                    image = Image.open(io.BytesIO(data))
                    return image
                await asyncio.sleep(0.1)
                
        try:
            camera = self.frame.camera
            if hasattr(camera, 'save_photo'):
                try:
                    result = await camera.save_photo()
                except TypeError:
                    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                        tmp_path = tmp.name
                    try:
                        result = await camera.save_photo(tmp_path)
                        result = tmp_path
                    finally:
                        pass
                image = self._coerce_image_result(result)
                if isinstance(image, Image.Image):
                    return image
            if hasattr(camera, 'take_photo'):
                result = await camera.take_photo()
                image = self._coerce_image_result(result)
                if isinstance(image, Image.Image):
                    return image
            if hasattr(camera, 'capture'):
                result = await camera.capture()
                image = self._coerce_image_result(result)
                if isinstance(image, Image.Image):
                    return image
            raise AttributeError("Frame camera has no supported capture method")
        except Exception as e:
            print(f"Error capturing image: {e}")
            return None

    def _coerce_image_result(self, result):
        """Convert SDK camera output to a PIL Image"""
        if result is None:
            return None
        if isinstance(result, Image.Image):
            return result
        if isinstance(result, (bytes, bytearray)):
            return Image.open(io.BytesIO(result))
        if isinstance(result, str) and os.path.exists(result):
            try:
                return Image.open(result)
            finally:
                try:
                    os.remove(result)
                except OSError:
                    pass
        return None
            
    async def perform_ocr(self, image):
        """Perform OCR on image with enhanced preprocessing"""
        try:
            # Save original for potential retry
            original = image.copy()
            
            # Step 1: Convert to RGB if needed (some images may be RGBA or P mode)
            if image.mode not in ('RGB', 'L'):
                image = image.convert('RGB')
            
            # Step 2: Resize for better OCR (optimal DPI is ~300)
            # Frame camera typically captures at lower resolution
            width, height = image.size
            scale_factor = max(2, min(4, 2000 / max(width, height)))
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            image = image.resize((new_width, new_height), Image.LANCZOS)
            
            # Step 3: Convert to grayscale
            if image.mode != 'L':
                image = image.convert('L')
            
            # Step 4: Enhance contrast
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.5)
            
            # Step 5: Sharpen to make text edges clearer
            image = image.filter(ImageFilter.SHARPEN)
            
            # Step 6: Denoise while preserving edges
            image = image.filter(ImageFilter.MedianFilter(size=3))
            
            # Step 7: Apply adaptive thresholding using numpy
            img_array = np.array(image)
            
            # Calculate adaptive threshold using local mean
            from scipy import ndimage
            local_mean = ndimage.uniform_filter(img_array.astype(np.float64), size=15)
            threshold = local_mean - 10
            binary = (img_array > threshold).astype(np.uint8) * 255
            image = Image.fromarray(binary, mode='L')
            
            # Step 8: Apply auto contrast for final adjustment
            image = ImageOps.autocontrast(image, cutoff=2)
            
            # Try multiple PSM modes and pick the best result
            configs = [
                r'--oem 3 --psm 6',   # Uniform block of text
                r'--oem 3 --psm 3',   # Fully automatic page segmentation
                r'--oem 3 --psm 11',  # Sparse text
            ]
            
            best_text = ""
            best_confidence = 0
            
            for config in configs:
                try:
                    # Get text with confidence data
                    data = pytesseract.image_to_data(image, config=config, lang='eng', output_type=pytesseract.Output.DICT)
                    
                    # Calculate average confidence for non-empty text
                    confidences = [int(c) for c, t in zip(data['conf'], data['text']) if t.strip() and int(c) > 0]
                    avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                    
                    text = pytesseract.image_to_string(image, config=config, lang='eng')
                    text = self._clean_ocr_text(text)
                    
                    # Prefer results with more text and higher confidence
                    score = avg_confidence * (1 + len(text) / 100)
                    
                    if score > best_confidence and len(text) > 10:
                        best_confidence = score
                        best_text = text
                except Exception:
                    continue
            
            # If no good result, try one more time with different preprocessing
            if not best_text or len(best_text) < 10:
                # Retry with simpler preprocessing on original
                simple_image = original.convert('L')
                simple_image = ImageOps.autocontrast(simple_image)
                width, height = simple_image.size
                simple_image = simple_image.resize((width * 3, height * 3), Image.LANCZOS)
                best_text = pytesseract.image_to_string(simple_image, config=r'--oem 3 --psm 3', lang='eng')
                best_text = self._clean_ocr_text(best_text)
            
            return best_text.strip()
        except ImportError as e:
            print(f"Missing dependency for OCR: {e}")
            print("Install with: pip install scipy numpy")
            # Fallback to basic OCR
            return await self._basic_ocr(image)
        except Exception as e:
            print(f"Error performing OCR: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def _basic_ocr(self, image):
        """Fallback basic OCR without numpy/scipy"""
        try:
            if image.mode != 'L':
                image = image.convert('L')
            image = ImageOps.autocontrast(image)
            width, height = image.size
            image = image.resize((width * 2, height * 2), Image.LANCZOS)
            text = pytesseract.image_to_string(image, config=r'--oem 3 --psm 3', lang='eng')
            return self._clean_ocr_text(text)
        except Exception as e:
            print(f"Basic OCR failed: {e}")
            return None
    
    def _clean_ocr_text(self, text):
        """Clean up OCR output text"""
        if not text:
            return ""
        
        import re
        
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
            
    def format_text(self, text):
        """Format text according to user settings"""
        font_size = self.settings.get('fontSize', 18)
        letter_spacing = float(self.settings.get('letterSpacing', 0))
        line_spacing = float(self.settings.get('lineSpacing', 1.5))
        
        # Adjust wrapping based on font size
        max_width = 60
        if font_size > 24:
            max_width = 40
        elif font_size > 20:
            max_width = 50
            
        # Apply letter spacing
        if letter_spacing > 0:
            spacer = ' ' * max(1, int(round(letter_spacing * 4)))
            text = '\n'.join(
                spacer.join(list(line)) if line.strip() else line
                for line in text.split('\n')
            )

        # Wrap text
        wrapped_lines = []
        for paragraph in text.split('\n'):
            if paragraph.strip():
                wrapped_lines.extend(textwrap.wrap(paragraph, width=max_width))
            else:
                wrapped_lines.append('')
        
        # Limit lines
        max_lines = 15
        if len(wrapped_lines) > max_lines:
            wrapped_lines = wrapped_lines[:max_lines]
            
        formatted_text = '\n'.join(wrapped_lines)

        # Apply line spacing (insert blank lines)
        if line_spacing > 1:
            extra_lines = max(0, int(round(line_spacing - 1)))
            if extra_lines:
                spaced_lines = []
                for line in wrapped_lines:
                    spaced_lines.append(line)
                    spaced_lines.extend([''] * extra_lines)
                formatted_text = '\n'.join(spaced_lines)
        
        return {
            'text': formatted_text,
            'settings': self.settings
        }
        
    async def display_text(self, formatted):
        """Display formatted text on Frame AR glasses"""
        if not FRAME_AVAILABLE:
            print(f"⚠️  Simulation: Would display on Frame:")
            print(f"   Text: {formatted['text'][:100]}...")
            print(f"   Font: {formatted['settings'].get('fontFamily')}")
            print(f"   Size: {formatted['settings'].get('fontSize')}px")
            return
            
        try:
            text = formatted['text']
            settings = formatted['settings']
            text_palette = self._hex_to_palette(settings.get('textColor', '#FFFFFF'), PaletteColors.WHITE)
            bg_palette = self._hex_to_palette(settings.get('backgroundColor', '#000000'), PaletteColors.VOID)
            
            # Clear display first
            await self.frame.display.clear()
            await asyncio.sleep(0.1)

            # Fill background using palette colors
            await self.frame.display.draw_rect_filled(
                0,
                0,
                640,
                400,
                0,
                bg_palette,
                bg_palette
            )

            # Show text on display using palette color
            await self.frame.display.show_text(
                text,
                align="top left",
                color=text_palette
            )
            
            print(f"✓ Text displayed on Frame")
            
        except Exception as e:
            print(f"Error displaying text: {e}")
            import traceback
            traceback.print_exc()

    def _hex_to_rgb(self, value):
        """Convert #RRGGBB to RGB tuple."""
        if not isinstance(value, str):
            return (255, 255, 255)
        value = value.strip().lstrip('#')
        if len(value) == 3:
            value = ''.join([c * 2 for c in value])
        if len(value) != 6:
            return (255, 255, 255)
        try:
            return tuple(int(value[i:i+2], 16) for i in (0, 2, 4))
        except ValueError:
            return (255, 255, 255)

    def _hex_to_palette(self, value, default_color):
        """Map a hex color to the closest supported palette color."""
        target = self._hex_to_rgb(value)
        palette_map = {
            PaletteColors.WHITE: (255, 255, 255),
            PaletteColors.GRAY: (128, 128, 128),
            PaletteColors.RED: (255, 0, 0),
            PaletteColors.ORANGE: (255, 165, 0),
            PaletteColors.YELLOW: (255, 255, 0),
            PaletteColors.GREEN: (0, 255, 0),
            PaletteColors.SKYBLUE: (135, 206, 235),
            PaletteColors.SEABLUE: (0, 191, 255),
            PaletteColors.NIGHTBLUE: (25, 25, 112),
            PaletteColors.BROWN: (139, 69, 19),
            PaletteColors.PINK: (255, 105, 180),
            PaletteColors.LIGHTGREEN: (144, 238, 144),
            PaletteColors.DARKGREEN: (0, 100, 0),
            PaletteColors.DARKBROWN: (101, 67, 33),
            PaletteColors.CLOUDBLUE: (176, 224, 230),
        }
        best_color = default_color
        best_dist = float('inf')
        for palette_color, rgb in palette_map.items():
            dist = sum((target[i] - rgb[i]) ** 2 for i in range(3))
            if dist < best_dist:
                best_dist = dist
                best_color = palette_color
        return best_color


class RequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for Frame server"""
    
    frame_handler = None
    loop = None
    
    def do_OPTIONS(self):
        """Handle CORS preflight"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        
    def do_GET(self):
        """Handle GET requests"""
        if self.path == '/status':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                'connected': self.frame_handler.connected,
                'frame_available': FRAME_AVAILABLE,
                'status': 'ready' if self.frame_handler.connected else 'disconnected'
            }
            
            self.wfile.write(json.dumps(response).encode())
        else:
            self.send_response(404)
            self.end_headers()
            
    def do_POST(self):
        """Handle POST requests"""
        if self.path == '/capture':
            try:
                # Read request body
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))
                
                # Run capture in background event loop
                future = asyncio.run_coroutine_threadsafe(
                    self.frame_handler.capture_and_process(data),
                    self.loop
                )
                result = future.result()
                
                # Send response
                self.send_response(200 if result['success'] else 500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                self.wfile.write(json.dumps(result).encode())
                
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                response = {'success': False, 'error': str(e)}
                self.wfile.write(json.dumps(response).encode())
        else:
            self.send_response(404)
            self.end_headers()
            
    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[Server] {format % args}")


def start_event_loop(loop):
    """Run asyncio loop forever in a background thread"""
    asyncio.set_event_loop(loop)
    loop.run_forever()


def main():
    """Main entry point"""
    print("\n" + "="*50)
    print("🎯 Relaxia Frame Server")
    print("="*50)
    
    # Initialize Frame handler
    handler = FrameHandler()
    RequestHandler.frame_handler = handler
    
    # Start background event loop
    loop = asyncio.new_event_loop()
    RequestHandler.loop = loop
    loop_thread = Thread(target=start_event_loop, args=(loop,), daemon=True)
    loop_thread.start()

    # Connect to Frame
    future = asyncio.run_coroutine_threadsafe(handler.connect(), loop)
    future.result()
    
    if not handler.connected and FRAME_AVAILABLE:
        print("\n⚠️  Warning: Could not connect to Frame glasses")
        print("   Make sure your Frame is:")
        print("   - Charged")
        print("   - Powered on")
        print("   - Bluetooth enabled")
        print("   - Paired with this computer\n")
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            return
    
    # Start HTTP server
    server_address = ('', 5001)  # Changed to 5001 to avoid macOS Control Center conflict
    
    # Handle port already in use
    try:
        httpd = HTTPServer(server_address, RequestHandler)
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print("\n❌ Error: Port 5001 is already in use!")
            print("   Kill the existing process or wait a moment and try again.")
            print("\n   To find and kill the process:")
            print("   lsof -i :5001")
            print("   kill -9 <PID>\n")
            return
        else:
            raise
    
    print(f"\n✓ Server running on http://localhost:5001")
    print("✓ Ready to receive capture requests")
    print("\nNext steps:")
    print("1. Open the web UI in your browser")
    print("2. Configure text settings")
    print("3. Click 'Send to Frame' to capture and display text")
    print("\nPress Ctrl+C to stop\n")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\nShutting down...")
        
        # Disconnect Frame
        asyncio.run_coroutine_threadsafe(handler.disconnect(), loop).result()
        
        httpd.server_close()
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(timeout=2)
        print("✓ Server stopped")


if __name__ == "__main__":
    main()
