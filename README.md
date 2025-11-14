# Wombat Camera Streamer

Stream the KIPR Wombat robotics controller camera to any web browser via MJPEG. The server runs directly on the Wombat and browsers connect to view the live feed.

## Quick Start

### 1. Deploy to Wombat
```bash
./deploy.py deploy --wombat-ip [wombat-ip]
```

### 2. Start Server
```bash
./deploy.py start --wombat-ip [wombat-ip]
```

### 3. View Stream
Open in any browser: **http://[wombat-ip]:5000**

## Architecture

**Important:** The server must run ON the Wombat (not your computer) because:
- Camera hardware is attached to the Wombat
- `_kipr` module only exists on Wombat firmware
- No remote API exists for camera access

```
┌─────────────────────┐
│  Wombat Controller  │
│                     │
│  📷 Camera          │
│  🐍 server.py       │
│  🌐 Flask :5000     │
└──────────┬──────────┘
           │ HTTP
           ▼
    ┌──────────────┐
    │  Browsers    │
    └──────────────┘
```

## Commands

All commands require `--wombat-ip <IP>` (default user: `kipr`, default port: `22`)

| Command | Description |
|---------|-------------|
| `deploy` | Copy files and install dependencies |
| `start` | Start the camera server |
| `stop` | Stop the camera server |
| `status` | Check if server is running |
| `logs` | View server logs |
| `clean` | Remove installation from Wombat |

**Examples:**
```bash
# Full workflow
./deploy.py deploy --wombat-ip [wombat-ip]
./deploy.py start --wombat-ip [wombat-ip]
./deploy.py status --wombat-ip [wombat-ip]

# Custom SSH user
./deploy.py deploy --wombat-ip [wombat-ip] --user root

# Stop server
./deploy.py stop --wombat-ip [wombat-ip]
```

## Manual Deployment

If you prefer manual deployment:

```bash
# Copy files
scp server.py kipr@[wombat-ip]:~/camera-stream/
scp requirements.txt kipr@[wombat-ip]:~/camera-stream/

# SSH to Wombat (default password: botball)
ssh kipr@[wombat-ip]

# Install & run
cd camera-stream
pip3 install --user -r requirements.txt
python3 server.py --port 5000 --fps 10 --quality 75
```

## Server Options

```bash
python3 server.py \
  --port 5000 \        # Web server port
  --fps 10 \           # Frames per second (5-15 recommended)
  --quality 75 \       # JPEG quality 1-100
  --resolution med     # Camera res: low, med, high, default
```

**Recommended settings:** FPS 5-10, quality 70-80, resolution med/low for best performance on Wombat's limited CPU.

## HTTP Endpoints

| Endpoint | Description |
|----------|-------------|
| `/` | Web viewer interface |
| `/video_feed` | Raw MJPEG stream |
| `/status` | JSON status info |

## Common Issues

### Cannot SSH to Wombat
- Check Wombat is powered on
- Verify network: `ping [wombat-ip]`
- Ensure SSH enabled in Wombat settings
- Default credentials: user `kipr`, password `botball`

### "_kipr module not found"
You're trying to run on your computer instead of the Wombat. Use `./deploy.py` to deploy to the Wombat.

### Server won't start
```bash
# Check logs
./deploy.py logs --wombat-ip [wombat-ip]

# Check if already running
./deploy.py status --wombat-ip [wombat-ip]
```

### Slow/choppy stream
- Lower FPS: `--fps 5`
- Lower quality: `--quality 60`
- Lower resolution: `--resolution low`
- Check WiFi signal strength

### Port already in use
```bash
./deploy.py stop --wombat-ip [wombat-ip]
```

## Finding Wombat IP

**Wombat display:** Settings → Network → IP Address

**Common IPs:**
- `192.168.125.1` - USB direct connection
- `192.168.1.x` - Home WiFi
- `10.0.0.x` - Competition network

**Network scan:**
```bash
nmap -sn 192.168.1.0/24
arp -a | grep -i wombat
```

## Performance

**Typical:** 8-10 FPS at 640×480, JPEG quality 75, ~200-400ms latency

See [DESIGN_DOC.md](DESIGN_DOC.md) for architecture details and optimization approach.

## Security

⚠️ **No authentication by default.** Only use on trusted/isolated networks. Stop server when not in use.

## Prerequisites

**Your computer:** SSH client, network access to Wombat

**Wombat:** Python 3 with `_kipr` module (included in firmware), SSH enabled (default user: `kipr`, password: `botball`), camera connected

## Development

Test scripts available in [scripts/](scripts/) directory:
- `test_camera_api.py` - Explore _kipr API
- `test_fast_access.py` - SWIG pointer optimization tests
- `test_optimized_capture.py` - Performance benchmarks
- `test_swig_methods.py` - Different SWIG access methods

## License

Open source - modify and distribute freely.

## Acknowledgments

Built for the KIPR BotBall robotics competition community.

KIPR libwallaby: https://github.com/kipr/libwallaby
