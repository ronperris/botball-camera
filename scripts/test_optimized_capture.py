#!/usr/bin/env python3
"""
Test the optimized frame capture method
Measures performance improvement
"""

import sys
import time
sys.path.append("/usr/lib")

try:
    import _kipr as kipr
    import numpy as np
    import ctypes
except ImportError as e:
    print(f"ERROR: Missing module: {e}")
    sys.exit(1)

print("=== Testing Optimized Frame Capture ===\n")

# Open camera
kipr.camera_open_at_res(kipr.LOW_RES)
width = kipr.get_camera_width()
height = kipr.get_camera_height()
elem_size = kipr.get_camera_element_size()
print(f"Camera: {width}x{height}, channels: {elem_size}\n")

# Test the fast method
print("Testing FAST method (numpy array conversion):")
num_frames = 10
start = time.time()

for i in range(num_frames):
    kipr.camera_update()
    frame_ptr = kipr.get_camera_frame()
    ptr_addr = int(frame_ptr)
    c_ptr = ctypes.cast(ptr_addr, ctypes.POINTER(ctypes.c_uint8))
    frame_array = np.ctypeslib.as_array(
        c_ptr,
        shape=(height, width, elem_size)
    )
    # Access the array to ensure it's valid
    _ = frame_array[0, 0, 0]

end = time.time()
elapsed = end - start
fps = num_frames / elapsed

print(f"  Captured {num_frames} frames in {elapsed:.3f} seconds")
print(f"  Average FPS: {fps:.1f}")
print(f"  Time per frame: {elapsed/num_frames*1000:.1f} ms")
print(f"  ✅ Fast method works!\n")

# Show frame stats
print("Frame data stats:")
print(f"  Shape: {frame_array.shape}")
print(f"  Min value: {frame_array.min()}")
print(f"  Max value: {frame_array.max()}")
print(f"  Mean value: {frame_array.mean():.1f}")

kipr.camera_close()

print("\n=== Test Complete ===")
print(f"\nThe optimized method can achieve ~{fps:.0f} FPS!")
