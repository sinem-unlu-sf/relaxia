# Relaxia - AR Text Reader for Dyslexic Users

An accessibility tool that captures real-world text using Brilliant Labs Frame AR glasses, performs OCR, and displays the text with customizable readability settings optimized for dyslexic users.

## 🎯 Features

- **Web UI**: Simple, mobile-friendly interface to configure text display preferences
- **Real-time OCR**: Fast text extraction from Frame camera images
- **AR Display**: Formatted text shown directly on Frame AR glasses
- **Customizable Settings**:
  - Font family (including OpenDyslexic)
  - Font size
  - Line spacing
  - Letter spacing
  - Text color
  - Background color

## 🏗️ System Architecture

```
┌─────────────┐         ┌──────────────┐         ┌────────────────┐
│   Web UI    │────────▶│ Vercel API   │────────▶│  Frame Glasses │
│  (Next.js)  │         │  (Serverless)│         │  (Python SDK)  │
└─────────────┘         └──────────────┘         └────────────────┘
                               │
                               ▼
                        ┌──────────────┐
                        │     OCR      │
                        │  (Tesseract) │
                        └──────────────┘
```

## 📁 Project Structure

```
relaxiawithweb/
├── app/                    # Next.js frontend
│   ├── layout.tsx         # Root layout
│   ├── page.tsx           # Main UI component
│   ├── page.module.css    # Styles
│   └── globals.css        # Global styles
├── api/                   # Vercel serverless functions
│   ├── ocr.py            # OCR endpoint
│   ├── format.py         # Text formatting endpoint
│   └── settings.py       # Settings storage endpoint
├── frame/                 # Frame integration
│   ├── frame_app.py      # Main Frame application
│   ├── test_frame.py     # Frame testing script
│   ├── config.py         # Configuration
│   └── requirements.txt  # Python dependencies
├── package.json          # Node.js dependencies
├── requirements.txt      # Python API dependencies
└── README.md            # This file
```

## 🚀 Setup Instructions

### Prerequisites

- **Node.js** 18+ and npm
- **Python** 3.8+
- **Brilliant Labs Frame** AR glasses
- **Tesseract OCR** installed on your system

### Install Tesseract OCR

**macOS:**
```bash
brew install tesseract
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr
```

**Windows:**
Download from: https://github.com/UB-Mannheim/tesseract/wiki

### 1. Clone and Install Dependencies

```bash
cd /Users/sinemunlu/relaxiawithweb

# Install Node.js dependencies
npm install

# Install Python dependencies for Frame
cd frame
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cd ..
```

### 2. Configure Frame Connection

Update the API URL in `frame/config.py` after deployment:

```python
API_BASE_URL = "https://your-app-name.vercel.app"
```

### 3. Deploy to Vercel

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Follow prompts and note your deployment URL
```

After deployment, update `frame/config.py` with your Vercel URL.

### 4. Run Frame Application

```bash
cd frame
source venv/bin/activate
python frame_app.py
```

## 🎮 Usage

### Setup for Local Development

1. **Start the Frame Server** (in one terminal):
```bash
cd frame
source venv/bin/activate  # On Windows: venv\Scripts\activate
python frame_server.py
```

The server will:
- Connect to your Frame glasses
- Start listening on http://localhost:5000
- Show connection status

2. **Start the Web UI** (in another terminal):
```bash
npm run dev
```

Visit http://localhost:3000

### Using the Application

1. **Configure Settings** in the web UI:
   - Select font family (OpenDyslexic recommended for dyslexic users)
   - Adjust font size (12-32px)
   - Set line spacing (1.0-3.0)
   - Set letter spacing (0-0.5em)
   - Choose text and background colors
   - Preview changes in real-time

2. **Capture Text**:
   - Point your Frame glasses at text you want to read
   - Click "Send to Frame" button in the web UI
   - Frame will:
     - Capture the current camera view
     - Perform OCR on the image
     - Format the text with your settings
     - Display it on the AR glasses

3. **Status Messages**:
   - "📸 Capturing text with Frame..." - Processing started
   - "✓ Displayed X characters" - Success!
   - "✗ Frame not connected..." - Make sure frame_server.py is running
   - "✗ No text detected..." - Try pointing at clearer text

### Web Interface

1. Open your deployed Vercel URL in a browser
2. Adjust readability settings:
   - Select font family (OpenDyslexic recommended for dyslexic users)
   - Adjust font size (12-32px)
   - Set line spacing (1.0-3.0)
   - Set letter spacing (0-0.5em)
   - Choose text and background colors
3. Preview changes in real-time
4. Click "Send to Frame" to save settings

### Frame Glasses

1. Ensure Frame is charged and paired
2. Run the Frame application: `python frame_app.py`
3. Point Frame camera at text
4. Press the Frame button to capture
5. View formatted text on AR display

## 🔧 Development

### Run Frontend Locally

```bash
npm run dev
```

Visit http://localhost:3000

### Test Frame Connection

```bash
cd frame
source venv/bin/activate
python test_frame.py
```

### API Endpoints

**POST /api/ocr**
- Accepts: `{ "image": "base64_image_data" }`
- Returns: `{ "text": "extracted_text", "success": true }`

**POST /api/format**
- Accepts: `{ "text": "raw_text", "settings": {...} }`
- Returns: `{ "formatted": {...}, "success": true }`

**GET/POST /api/settings**
- GET: Returns current settings
- POST: Saves new settings
- Body: User preference object

## ⚡ Performance Optimization

### OCR Speed
- Images are converted to grayscale before OCR
- Tesseract uses optimized PSM mode (6) for uniform text blocks
- Configurable timeout prevents hanging

### Display Optimization
- Text is wrapped to fit Frame's 640x400 display
- Character limit adjusted based on font size
- Maximum 15 lines per screen

### Network Efficiency
- Settings stored server-side to minimize requests
- Base64 image encoding for direct API transmission
- Minimal payload sizes

## 🔒 Important Notes

### Tesseract on Vercel
Vercel serverless functions have limitations with system binaries. For production:
1. Consider using **Google Cloud Vision API** or **AWS Textract**
2. Or deploy OCR service separately (e.g., on AWS Lambda with custom layer)
3. Current implementation assumes Tesseract is available

### Frame SDK
The Frame Python SDK API may vary. Refer to official documentation:
- https://docs.brilliant.xyz/frame/frame-sdk-python/

Adjust `frame_app.py` methods according to actual SDK capabilities.

## 🐛 Troubleshooting

**"Frame not connected" error when clicking Send to Frame:**
- Make sure `frame_server.py` is running in a separate terminal
- Check that Frame glasses are:
  - Charged and powered on
  - Bluetooth enabled and paired
  - Within range of your computer
- Try restarting the Frame server

**Frame SDK not installed:**
- The server will run in simulation mode for testing
- Install Frame SDK: `pip install frame-sdk`
- Check official docs: https://docs.brilliant.xyz/frame/

**No text detected:**
- Ensure the text is clear and well-lit
- Try adjusting the camera angle
- Make sure text is in focus
- Printed text works better than handwritten

**OCR not working on Vercel:**
- Vercel doesn't include Tesseract by default
- Solution: Use cloud OCR service (Google Vision, AWS Textract)

**Frame not connecting:**
- Run the test script: `python test_frame.py`
- Check Frame SDK installation: `pip list | grep frame`
- Ensure only one application is trying to connect to Frame at a time
- Try unpairing and re-pairing the Frame glasses

**Text not displaying correctly:**
- Check Frame display resolution in SDK docs
- Adjust `max_width` and `max_lines` in `api/format.py`

**Settings not persisting:**
- Current implementation uses in-memory storage
- For production, use Redis, PostgreSQL, or Vercel KV

## 📚 Resources

- **Frame SDK Documentation**: https://docs.brilliant.xyz/frame/
- **Tesseract OCR**: https://github.com/tesseract-ocr/tesseract
- **Next.js Documentation**: https://nextjs.org/docs
- **Vercel Deployment**: https://vercel.com/docs

## 🎨 Customization

### Add More Fonts
Edit `app/page.tsx`:
```tsx
<option value="YourFont">Your Font Name</option>
```

### Adjust Display Constraints
Edit `api/format.py`:
```python
max_width = 60  # characters per line
max_lines = 15  # lines per screen
```

### Change Capture Trigger
Edit `frame/frame_app.py`:
```python
# Modify wait_for_button() or add timer-based capture
```

## 📄 License

MIT License - Feel free to use and modify for your needs.

## 🤝 Contributing

Contributions welcome! This is a proof-of-concept focused on accessibility for dyslexic users.

---

**Built with ❤️ for accessibility**
