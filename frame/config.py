"""
Configuration file for Relaxia
Update these settings before running
"""

# API Configuration
API_BASE_URL = "https://your-vercel-app.vercel.app"  # Update after Vercel deployment

# Frame Configuration
FRAME_AUTO_CONNECT = True
FRAME_BUTTON_MODE = "single_press"  # or "double_press"

# OCR Configuration
OCR_LANGUAGE = "eng"  # Tesseract language code
OCR_TIMEOUT = 10  # seconds

# Display Configuration
DEFAULT_FONT_SIZE = 18
DEFAULT_TEXT_COLOR = "#000000"
DEFAULT_BG_COLOR = "#FFFACD"
MAX_DISPLAY_LINES = 15
