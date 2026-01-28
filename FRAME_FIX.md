# ✅ Frame Connection Fix Applied

## What Was Fixed

1. **Updated Frame SDK imports** to use the correct library:
   - Changed from `frame_sdk.Frame` to `frame_ble.FrameBle` and `frame_msg.FrameMsg`
   
2. **Fixed Frame connection logic**:
   - Updated `connect()` to use `FrameBle()` and proper async connection
   - Updated camera capture to use `FrameMsg.photo()` and receive image data
   - Updated display to use `FrameMsg.text()` and `FrameMsg.clear()`

3. **Added port conflict handling**:
   - Server now detects when port 5000 is already in use
   - Provides helpful error messages with commands to fix it
   - Created `stop.sh` script to kill existing servers
   - Updated `start.sh` to automatically kill old processes

## How to Use Now

### Step 1: Install Frame SDK
```bash
cd frame
source venv/bin/activate
pip install frame-sdk
```

### Step 2: Pair Your Frame Glasses
1. Turn on Frame glasses
2. Open Bluetooth settings on your Mac
3. Find "Frame" device and connect/pair it

### Step 3: Test Frame Connection (Optional but Recommended)
```bash
python test_frame.py
```

You should see successful connection and test messages.

### Step 4: Start the Server
```bash
./start.sh
```

The server will:
- Stop any existing server on port 5000
- Check dependencies
- Connect to Frame glasses
- Start listening on http://localhost:5000

### Step 5: Start Web UI (in another terminal)
```bash
cd ..
npm run dev
```

Visit http://localhost:3000

### Step 6: Use It!
1. Point Frame glasses at text
2. Configure settings in web UI
3. Click "Send to Frame"
4. Frame will capture, OCR, and display!

## New Files Created

- `frame/stop.sh` - Script to stop the server
- `frame/TROUBLESHOOTING.md` - Detailed troubleshooting guide

## Commands Cheat Sheet

```bash
# Start server
cd frame && ./start.sh

# Stop server
cd frame && ./stop.sh

# Test Frame connection
cd frame && source venv/bin/activate && python test_frame.py

# Check server status
curl http://localhost:5000/status

# Kill process on port 5000 manually
lsof -i :5000
kill -9 <PID>
```

## Next Steps

Try running the server now:
```bash
cd frame
./start.sh
```

If it still doesn't connect to Frame, see `frame/TROUBLESHOOTING.md` for detailed help!
