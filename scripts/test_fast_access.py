#!/usr/bin/env python3
"""
Test converting SWIG pointers to usable Python data
This should enable fast frame access without pixel-by-pixel iteration
"""

import sys
sys.path.append("/usr/lib")

try:
    import _kipr as kipr
    import numpy as np
    import ctypes
except ImportError as e:
    print(f"ERROR: Missing module: {e}")
    sys.exit(1)

print("=== Testing Fast Frame Access ===\n")

# Open camera
print("1. Opening camera at LOW_RES...")
result = kipr.camera_open_at_res(kipr.LOW_RES)
if result != 1:
    print("   ERROR: Failed to open camera")
    sys.exit(1)

width = kipr.get_camera_width()
height = kipr.get_camera_height()
elem_size = kipr.get_camera_element_size()
print(f"   Resolution: {width}x{height}, channels: {elem_size}\n")

# Update camera
print("2. Updating camera...")
kipr.camera_update()
print("   Done\n")

# Method 1: Try converting full frame using ctypes
print("3. Method 1: Converting full frame to numpy array...")
try:
    frame_ptr = kipr.get_camera_frame()

    # Calculate total size
    total_bytes = width * height * elem_size

    # Try to convert SWIG pointer to ctypes pointer
    # SWIG often stores the pointer address as an integer attribute
    if hasattr(frame_ptr, 'this'):
        # Get the actual pointer value
        ptr_addr = int(frame_ptr.this)
    else:
        # Try to cast directly
        ptr_addr = int(frame_ptr)

    print(f"   Pointer address: 0x{ptr_addr:x}")
    print(f"   Total bytes: {total_bytes}")

    # Create ctypes pointer
    c_ptr = ctypes.cast(ptr_addr, ctypes.POINTER(ctypes.c_uint8))

    # Convert to numpy array
    frame_array = np.ctypeslib.as_array(c_ptr, shape=(height, width, elem_size))

    print(f"   ✅ Success!")
    print(f"   Array shape: {frame_array.shape}")
    print(f"   Array dtype: {frame_array.dtype}")
    print(f"   Sample pixels (top-left 3x3, channel 0):")
    print(f"   {frame_array[0:3, 0:3, 0]}")

except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

print()

# Method 2: Try converting single row
print("4. Method 2: Converting single row to numpy array...")
try:
    row_ptr = kipr.get_camera_frame_row(0)

    # Calculate row size
    row_bytes = width * elem_size

    # Get pointer address
    if hasattr(row_ptr, 'this'):
        ptr_addr = int(row_ptr.this)
    else:
        ptr_addr = int(row_ptr)

    print(f"   Pointer address: 0x{ptr_addr:x}")
    print(f"   Row bytes: {row_bytes}")

    # Create ctypes pointer
    c_ptr = ctypes.cast(ptr_addr, ctypes.POINTER(ctypes.c_uint8))

    # Convert to numpy array
    row_array = np.ctypeslib.as_array(c_ptr, shape=(width, elem_size))

    print(f"   ✅ Success!")
    print(f"   Row shape: {row_array.shape}")
    print(f"   Sample pixels (first 5 pixels):")
    print(f"   {row_array[0:5, :]}")

except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

print()

# Close camera
print("5. Closing camera...")
kipr.camera_close()
print("   Done\n")

print("=== Test Complete ===")
print("\nIf Method 1 succeeded, you can now:")
print("- Access entire frame as numpy array: O(1) operation")
print("- Use numpy operations for fast processing")
print("- Avoid slow pixel-by-pixel iteration")
