# Design Documentation

## User Stories

**As a BotBall coach**, I want to view my robot's camera feed on my laptop so I can help debug vision-based navigation without standing next to the robot.

**As a student competitor**, I want to monitor my robot's camera on my phone during a practice run so I can see what the robot sees in real-time from across the room.

**As a team**, we want to share the camera view with multiple devices simultaneously so coaches, students, and parents can all watch the robot's perspective during competition runs.

## Scope

### In-Scope

- Real-time MJPEG streaming from Wombat camera to web browsers
- Multi-viewer support (multiple browsers simultaneously)
- Simple deployment via SSH from development machine
- Remote server management (start, stop, status, logs)
- Performance optimization for Wombat's limited hardware
- Cross-platform browser compatibility (desktop and mobile)
- Basic status API for monitoring

### Out-of-Scope

- Video recording/saving frames to disk
- Authentication/authorization
- Multiple camera support
- Advanced features (zoom, filters, overlays)
- WebRTC or other streaming protocols
- Custom Wombat firmware modifications
- Standalone desktop/mobile apps

## Architecture

### Server-on-Device Model

The server runs **directly on the Wombat controller**, not on a separate computer. This is mandatory because:

- `_kipr` Python module only exists on Wombat firmware
- Camera hardware is physically attached to Wombat
- No HTTP API exists to access camera remotely

```
Wombat Controller               Web Browsers
┌─────────────────┐             ┌──────────────┐
│ Camera Hardware │             │   Laptop     │
│        ↓        │    HTTP     │   Phone      │
│  _kipr module   │◄────────────│   Tablet     │
│        ↓        │             └──────────────┘
│  Flask Server   │
│  (server.py)    │
└─────────────────┘
```

## Technical Decisions

### MJPEG Streaming

**Choice:** Motion JPEG over HTTP multipart responses

**Why:**
- Universal browser support (no plugins/codecs needed)
- Simple implementation (HTTP + JPEG frames)
- Works on mobile devices without special handling
- No WebRTC complexity or NAT traversal issues

**Tradeoff:** Higher bandwidth than H.264, but acceptable for local network use.

### Flask Framework

**Why:**
- Lightweight and minimal overhead
- Easy MJPEG multipart streaming
- Runs well on ARM processors
- No need for async complexity (single camera source)

### Performance Optimization

**Problem:** `_kipr.get_camera_pixel(x, y)` requires 307,200 function calls per frame (640×480), causing <1 FPS performance.

**Solution:** Direct memory access via SWIG pointers

```python
# Slow approach (< 1 FPS)
for y in range(height):
    for x in range(width):
        pixel = kipr.get_camera_pixel(x, y)
        # Extract RGB...

# Fast approach (8-10 FPS)
frame_ptr = kipr.get_camera_frame()
np_array = numpy.ctypeslib.as_array(frame_ptr, shape=(height, width, 3))
```

**Key insight:** SWIG exposes raw C memory - we access it directly with ctypes/numpy instead of going through Python wrapper functions.

## Constraints & Tradeoffs

### Hardware Limitations

**Wombat specs (Raspberry Pi 3 Model B+ based):**
- CPU: BCM2835 quad-core ARMv8 64-bit @ 1.4GHz
- RAM: 908 MB total (557 MB available)
- Python: 3.9.2
- No hardware JPEG encoding
- Software-based frame processing

**Result:** Target 5-10 FPS, 640×480 resolution max

### Deployment Model

**SSH-based deployment** chosen because:
- Wombat has SSH built-in
- No need for custom Wombat firmware
- Simple file transfer with scp
- Easy remote management

**Tradeoff:** Requires network access and SSH credentials.

### Security

**No authentication** by design:
- Simplicity for competition/educational use
- Wombat typically on isolated networks
- Users responsible for network security

**Not suitable for:** Production environments, public networks

## Alternative Approaches Considered

### 1. C/C++ Implementation
**Pros:** Direct libwallaby access, potentially faster
**Cons:** Harder to modify, requires compilation
**Decision:** Python sufficient for educational context

### 2. WebRTC
**Pros:** Better compression, lower latency
**Cons:** Complex signaling, NAT issues, browser API complexity
**Decision:** MJPEG simpler and "just works"

### 3. Separate Proxy Server
**Pros:** Offload processing from Wombat
**Cons:** Requires `_kipr` HTTP API (doesn't exist)
**Decision:** Not possible without firmware changes

## Future Improvements

- **Recording:** Save frames to disk during runs
- **Multi-camera:** Support multiple USB cameras
- **Config file:** Avoid command-line flags
- **Auto-discovery:** mDNS/Bonjour for finding Wombat IP
