# Quick Start Guide

## Running Relaxia Locally

### Step 1: Install Dependencies

```bash
# Install Node.js dependencies
npm install

# Install Python dependencies
cd frame
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cd ..
```

### Step 2: Prepare Your Frame Glasses

1. Charge your Brilliant Labs Frame glasses
2. Turn them on
3. Enable Bluetooth on your computer
4. Pair the Frame glasses with your computer

### Step 3: Start the Frame Server

Open a terminal and run:

```bash
cd frame
source venv/bin/activate  # Windows: venv\Scripts\activate
python frame_server.py
```

You should see:
```
🎯 Relaxia Frame Server
Connecting to Frame glasses...
✓ Connected to Frame
✓ Server running on http://localhost:5000
```

**Note:** If Frame SDK is not installed, the server will run in simulation mode for testing.

### Step 4: Start the Web UI

Open a **new terminal** (keep the Frame server running) and run:

```bash
npm run dev
```

Visit: http://localhost:3000

### Step 5: Use the Application

1. **Configure your preferences** in the web UI:
   - Font family (try OpenDyslexic)
   - Font size
   - Spacing
   - Colors

2. **Point your Frame glasses** at some text (a book, sign, screen, etc.)

3. **Click "Send to Frame"** button

4. **Watch the magic happen:**
   - Frame captures the image
   - OCR extracts the text
   - Text appears formatted on your AR glasses!

## Troubleshooting

### "Frame not connected" Error

**The frame_server.py is not running:**
- Open a new terminal
- Navigate to the `frame` directory
- Activate venv and run `python frame_server.py`

**Frame glasses not paired:**
- Check Bluetooth settings
- Make sure Frame is on and charged
- Try unpairing and re-pairing

### CORS Errors in Browser

This is normal for localhost development. The server includes CORS headers to allow this.

### "No text detected"

- Make sure there's actual text in front of the Frame camera
- Ensure good lighting
- Text should be clear and in focus
- Printed text works better than handwritten

## Testing Without Frame Glasses

If you don't have Frame glasses yet or want to test the system:

1. The server will automatically run in **simulation mode**
2. It will create a test image with sample text
3. You can see the full pipeline working in the terminal output

## Next Steps

Once everything is working locally:
1. Deploy the web UI to Vercel (see main README)
2. Update `frame/config.py` with your deployment URL
3. Run the Frame server on a device near your glasses
4. Access the web UI from any device to control settings

## Need Help?

Check the main [README.md](README.md) for detailed documentation and troubleshooting.
