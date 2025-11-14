#!/usr/bin/env python3
"""
Test script to explore the _kipr camera API
Run this ON the Wombat to discover fast frame access methods
"""

import sys
sys.path.append("/usr/lib")

try:
    import _kipr as kipr
except ImportError:
    print("ERROR: Must run on Wombat with _kipr module")
    sys.exit(1)

print("=== Testing Wombat Camera API ===\n")

# Initialize camera
print("1. Opening camera at LOW_RES...")
result = kipr.camera_open_at_res(kipr.LOW_RES)
print(f"   Result: {result}")

if result != 1:
    print("   ERROR: Failed to open camera")
    sys.exit(1)

width = kipr.get_camera_width()
height = kipr.get_camera_height()
print(f"   Resolution: {width}x{height}\n")

# Update camera
print("2. Calling camera_update()...")
kipr.camera_update()
print("   Done\n")

# Test get_camera_frame()
print("3. Testing get_camera_frame()...")
try:
    frame = kipr.get_camera_frame()
    print(f"   Type: {type(frame)}")
    print(f"   Value: {frame}")
    if hasattr(frame, '__len__'):
        print(f"   Length: {len(frame)}")
    if hasattr(frame, 'shape'):
        print(f"   Shape: {frame.shape}")
except Exception as e:
    print(f"   ERROR: {e}")

print()

# Test get_camera_frame_row()
print("4. Testing get_camera_frame_row(0)...")
try:
    row = kipr.get_camera_frame_row(0)
    print(f"   Type: {type(row)}")
    print(f"   Value: {row}")
    if hasattr(row, '__len__'):
        print(f"   Length: {len(row)}")
except Exception as e:
    print(f"   ERROR: {e}")

print()

# Test get_camera_element_size()
print("5. Testing get_camera_element_size()...")
try:
    elem_size = kipr.get_camera_element_size()
    print(f"   Element size: {elem_size}")
except Exception as e:
    print(f"   ERROR: {e}")

print()

# Close camera
print("6. Closing camera...")
kipr.camera_close()
print("   Done\n")

print("=== Test Complete ===")
print("\nNEXT STEPS:")
print("Look at the output above to find:")
print("1. Does get_camera_frame() return usable data?")
print("2. Does get_camera_frame_row() return row data?")
print("3. Can we avoid pixel-by-pixel access?")
