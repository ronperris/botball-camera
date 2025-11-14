#!/usr/bin/env python3
"""
Explore different methods to extract data from SWIG pointers
Try multiple approaches to find what works
"""

import sys
sys.path.append("/usr/lib")

try:
    import _kipr as kipr
except ImportError:
    print("ERROR: Must run on Wombat with _kipr module")
    sys.exit(1)

print("=== Exploring SWIG Pointer Methods ===\n")

# Open camera
kipr.camera_open_at_res(kipr.LOW_RES)
width = kipr.get_camera_width()
height = kipr.get_camera_height()
elem_size = kipr.get_camera_element_size()
kipr.camera_update()

frame_ptr = kipr.get_camera_frame()

print(f"Camera: {width}x{height}, channels: {elem_size}")
print(f"Frame pointer type: {type(frame_ptr)}\n")

# Explore what attributes/methods the SWIG object has
print("1. SWIG object attributes:")
attrs = [a for a in dir(frame_ptr) if not a.startswith('_')]
for attr in attrs:
    print(f"   - {attr}")
print()

# Try different ways to access the data
print("2. Trying different access methods:\n")

# Method A: Direct indexing
print("   A. Direct indexing (frame_ptr[0]):")
try:
    val = frame_ptr[0]
    print(f"      ✅ frame_ptr[0] = {val} (type: {type(val)})")
except Exception as e:
    print(f"      ❌ Failed: {e}")

# Method B: Iteration
print("   B. Iteration (list(frame_ptr)):")
try:
    # Only try first 10 bytes to avoid hanging
    result = []
    for i in range(10):
        result.append(frame_ptr[i])
    print(f"      ✅ First 10 bytes: {result}")
except Exception as e:
    print(f"      ❌ Failed: {e}")

# Method C: Check for 'this' attribute (common in SWIG)
print("   C. SWIG 'this' attribute:")
try:
    if hasattr(frame_ptr, 'this'):
        this_val = frame_ptr.this
        print(f"      ✅ frame_ptr.this = {this_val} (type: {type(this_val)})")
    else:
        print(f"      ❌ No 'this' attribute")
except Exception as e:
    print(f"      ❌ Failed: {e}")

# Method D: Check for buffer protocol
print("   D. Buffer protocol:")
try:
    mv = memoryview(frame_ptr)
    print(f"      ✅ memoryview created: {mv}")
    print(f"         Format: {mv.format}, Shape: {mv.shape}")
except Exception as e:
    print(f"      ❌ Failed: {e}")

# Method E: Try ctypes cast
print("   E. ctypes cast:")
try:
    import ctypes
    # Try casting to c_void_p first
    addr = ctypes.cast(frame_ptr, ctypes.c_void_p).value
    print(f"      ✅ Pointer address: 0x{addr:x}")
except Exception as e:
    print(f"      ❌ Failed: {e}")

# Method F: Check __int__ or __long__ conversion
print("   F. Integer conversion:")
try:
    addr = int(frame_ptr)
    print(f"      ✅ int(frame_ptr) = 0x{addr:x}")
except Exception as e:
    print(f"      ❌ Failed: {e}")

print()

# Test the same with row pointer
print("3. Testing get_camera_frame_row(0):\n")
row_ptr = kipr.get_camera_frame_row(0)

print("   A. Direct indexing (row_ptr[0]):")
try:
    val = row_ptr[0]
    print(f"      ✅ row_ptr[0] = {val}")
except Exception as e:
    print(f"      ❌ Failed: {e}")

print()

kipr.camera_close()

print("=== Exploration Complete ===")
print("\nLook for methods marked with ✅ above.")
print("These are the working approaches to extract data from SWIG pointers.")
