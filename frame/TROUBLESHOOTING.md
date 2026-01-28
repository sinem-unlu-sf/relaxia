# Frame Connection Troubleshooting

## Issue: Frame Not Connecting

### Prerequisites Checklist

1. **Frame SDK Installed**
   ```bash
   cd frame
   source venv/bin/activate
   pip install frame-sdk
   ```

2. **Frame Glasses Status**
   - [ ] Frame is charged (check battery LED)
   - [ ] Frame is powered on
   - [ ] Bluetooth is enabled on your computer
   - [ ] Frame is paired with your computer in Bluetooth settings

3. **Pairing Frame**
   - On macOS: System Settings → Bluetooth
   - Look for "Frame" device
   - Click "Connect" or "Pair"

### Testing Connection

Run the test script to verify Frame connection:
```bash
cd frame
source venv/bin/activate
python test_frame.py
```

You should see:
```
Connecting to Frame...
✓ Connected successfully
✓ Display test complete
✓ Camera capture requested
✓ Received image data
```

### Common Errors

#### Error: "No module named 'frame_ble'"
**Solution:** Install Frame SDK
```bash
pip install frame-sdk
```

#### Error: "Address already in use" (Port 5000)
**Solution:** Kill existing process
```bash
./stop.sh
# Then restart
./start.sh
```

Or manually:
```bash
lsof -i :5000
kill -9 <PID>
```

#### Error: "Failed to connect to Frame"
**Possible causes:**
1. Frame not powered on
2. Bluetooth not enabled
3. Frame not paired
4. Another app using Frame connection

**Solution:**
1. Restart Frame glasses (hold power button)
2. Check Bluetooth settings
3. Unpair and re-pair Frame
4. Close other apps that might use Frame

#### Error: Frame connects but no image received
**Solution:**
- Frame camera might need time to initialize
- Try test_frame.py first
- Check Frame camera is not blocked

### Server Status

Check if server is running:
```bash
curl http://localhost:5000/status
```

Should return:
```json
{"connected": true, "frame_available": true, "status": "ready"}
```

### Simulation Mode

If Frame SDK is not installed or Frame is not available, the server runs in **simulation mode**:
- Uses test images with sample text
- Logs actions to console
- Useful for testing without hardware

### Need More Help?

1. Check Frame SDK docs: https://docs.brilliant.xyz/frame/
2. Check Frame battery level
3. Try rebooting your computer
4. Ensure no other Bluetooth devices interfering
