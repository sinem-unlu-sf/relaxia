"""
Simple test script for Frame integration
Tests camera capture and display without OCR
"""

import asyncio
from frame_sdk import Frame


async def test_frame():
    """Test basic Frame functionality"""
    print("Initializing Frame test...")
    
    frame = Frame()
    
    try:
        # Connect to Frame
        print("Connecting to Frame...")
        await frame.ensure_connected()
        print("✓ Connected successfully")
        
        # Test display
        print("\nTesting display...")
        await frame.display.clear()
        await asyncio.sleep(0.2)
        await frame.display.show_text("Hello from Relaxia!", align="middle")
        print("✓ Display test complete")
        
        await asyncio.sleep(3)
        
        # Test camera
        print("\nTesting camera...")
        image_data = await frame.camera.save_photo()
        print(f"✓ Camera test complete. Received {len(image_data) if isinstance(image_data, bytes) else 'image'} data")
        
        # Show success message
        await frame.display.clear()
        await frame.display.show_text("All tests passed!", align="middle")
        
        await asyncio.sleep(2)
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Disconnect
        print("\nDisconnecting...")
        await frame.bluetooth.disconnect()
        print("✓ Disconnected")


if __name__ == "__main__":
    asyncio.run(test_frame())
