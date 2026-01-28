"""
Relaxia Frame Integration
Main script for capturing text with Frame camera and displaying formatted text on AR glasses
"""

import asyncio
import requests
import base64
from frame import Frame
import io
from PIL import Image

# Configuration
API_BASE_URL = "https://your-vercel-app.vercel.app"  # Update this after deployment

class RelaxiaFrame:
    def __init__(self):
        self.frame = Frame()
        self.settings = {}
        
    async def initialize(self):
        """Initialize connection to Frame glasses"""
        print("Connecting to Frame...")
        await self.frame.connect()
        print("✓ Connected to Frame")
        
        # Fetch current settings from API
        await self.fetch_settings()
        
    async def fetch_settings(self):
        """Fetch user settings from the API"""
        try:
            response = requests.get(f"{API_BASE_URL}/api/settings")
            if response.status_code == 200:
                data = response.json()
                self.settings = data.get('settings', {})
                print(f"✓ Settings loaded: {self.settings}")
            else:
                print("Using default settings")
                self.settings = {
                    'fontFamily': 'Arial',
                    'fontSize': 18,
                    'lineSpacing': 1.5,
                    'letterSpacing': 0.12,
                    'textColor': '#000000',
                    'backgroundColor': '#FFFACD'
                }
        except Exception as e:
            print(f"Error fetching settings: {e}")
            
    async def capture_image(self):
        """Capture an image using Frame's camera"""
        print("Capturing image...")
        try:
            # Trigger camera capture
            image_data = await self.frame.camera.capture()
            print("✓ Image captured")
            return image_data
        except Exception as e:
            print(f"Error capturing image: {e}")
            return None
            
    async def perform_ocr(self, image_data):
        """Send image to OCR API and get extracted text"""
        print("Performing OCR...")
        try:
            # Convert image to base64
            img_byte_arr = io.BytesIO()
            image_data.save(img_byte_arr, format='PNG')
            img_byte_arr = img_byte_arr.getvalue()
            base64_image = base64.b64encode(img_byte_arr).decode('utf-8')
            
            # Send to OCR API
            response = requests.post(
                f"{API_BASE_URL}/api/ocr",
                json={'image': f"data:image/png;base64,{base64_image}"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                text = data.get('text', '')
                print(f"✓ OCR complete. Extracted {len(text)} characters")
                return text
            else:
                print(f"OCR failed: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"Error performing OCR: {e}")
            return None
            
    async def format_text(self, text):
        """Send text to formatting API with user settings"""
        print("Formatting text...")
        try:
            response = requests.post(
                f"{API_BASE_URL}/api/format",
                json={
                    'text': text,
                    'settings': self.settings
                },
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                formatted = data.get('formatted', {})
                print("✓ Text formatted")
                return formatted
            else:
                print(f"Formatting failed: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"Error formatting text: {e}")
            return None
            
    async def display_text(self, formatted_text):
        """Display formatted text on Frame AR glasses"""
        print("Displaying on Frame...")
        try:
            text = formatted_text.get('text', '')
            font_size = formatted_text.get('fontSize', 18)
            text_color = formatted_text.get('textColor', '#000000')
            bg_color = formatted_text.get('backgroundColor', '#FFFACD')
            
            # Clear previous display
            await self.frame.display.clear()
            
            # Display text with formatting
            # Note: Frame SDK may have specific methods for styling
            # This is a simplified version - adjust based on actual SDK capabilities
            await self.frame.display.show_text(
                text,
                font_size=font_size,
                color=text_color,
                background=bg_color
            )
            
            print("✓ Text displayed on Frame")
            
        except Exception as e:
            print(f"Error displaying text: {e}")
            
    async def run_capture_cycle(self):
        """Run a complete capture-OCR-display cycle"""
        print("\n--- Starting capture cycle ---")
        
        # 1. Capture image
        image = await self.capture_image()
        if not image:
            return
            
        # 2. Perform OCR
        text = await self.perform_ocr(image)
        if not text:
            await self.frame.display.show_text("No text detected")
            return
            
        # 3. Format text
        formatted = await self.format_text(text)
        if not formatted:
            return
            
        # 4. Display on Frame
        await self.display_text(formatted)
        
        print("--- Cycle complete ---\n")
        
    async def run(self):
        """Main run loop"""
        await self.initialize()
        
        print("\n=== Relaxia AR Text Reader ===")
        print("Press the Frame button to capture text")
        print("Press Ctrl+C to exit\n")
        
        try:
            while True:
                # Wait for button press on Frame
                # This is a simplified version - implement based on Frame SDK events
                button_pressed = await self.frame.wait_for_button()
                
                if button_pressed:
                    await self.run_capture_cycle()
                    
                # Small delay to prevent rapid captures
                await asyncio.sleep(0.5)
                
        except KeyboardInterrupt:
            print("\nShutting down...")
            await self.frame.disconnect()
            print("✓ Disconnected from Frame")


async def main():
    """Entry point"""
    relaxia = RelaxiaFrame()
    await relaxia.run()


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
