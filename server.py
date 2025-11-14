#!/usr/bin/env python3
"""
BotBall KIPR Wombat Camera Streaming Server
THIS RUNS ON THE WOMBAT - Uses _kipr module to access camera

Serves camera feed to web browsers via MJPEG streaming
"""

import argparse
import logging
import time
import sys
import ctypes
from io import BytesIO

# Add Wombat library path
sys.path.append("/usr/lib")

try:
    import _kipr as kipr
    KIPR_AVAILABLE = True
except ImportError:
    KIPR_AVAILABLE = False
    print("WARNING: _kipr module not available. This must run on a Wombat.")

from flask import Flask, Response, render_template_string
import numpy as np
from PIL import Image

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Camera state
camera_initialized = False
camera_width = 0
camera_height = 0


def initialize_camera(resolution=None):
    """Initialize the Wombat camera"""
    global camera_initialized, camera_width, camera_height

    if not KIPR_AVAILABLE:
        logger.error("_kipr module not available - cannot initialize camera")
        return False

    try:
        # Open camera at specified resolution
        if resolution == "low":
            result = kipr.camera_open_at_res(kipr.LOW_RES)
        elif resolution == "med":
            result = kipr.camera_open_at_res(kipr.MED_RES)
        elif resolution == "high":
            result = kipr.camera_open_at_res(kipr.HIGH_RES)
        else:
            result = kipr.camera_open()  # Default resolution

        if result != 1:
            logger.error(f"Failed to open camera: {result}")
            return False

        # Get camera dimensions
        camera_width = kipr.get_camera_width()
        camera_height = kipr.get_camera_height()

        logger.info(f"Camera initialized: {camera_width}x{camera_height}")
        camera_initialized = True
        return True

    except Exception as e:
        logger.error(f"Error initializing camera: {e}")
        return False


def get_frame_as_jpeg(quality=85):
    """
    Capture a frame from the Wombat camera and convert to JPEG
    FAST VERSION - Uses direct memory access via numpy

    Returns:
        bytes: JPEG image data, or None if failed
    """
    if not camera_initialized:
        logger.error("Camera not initialized")
        return None

    try:
        # Update camera to get latest frame
        kipr.camera_update()

        # Get raw frame pointer from KIPR
        frame_ptr = kipr.get_camera_frame()

        # Convert SWIG pointer to memory address
        ptr_addr = int(frame_ptr)

        # Get element size (1 for grayscale, 3 for RGB)
        elem_size = kipr.get_camera_element_size()

        # Create ctypes pointer to the raw frame data
        c_ptr = ctypes.cast(ptr_addr, ctypes.POINTER(ctypes.c_uint8))

        # Convert to numpy array - FAST! No pixel-by-pixel iteration
        frame_array = np.ctypeslib.as_array(
            c_ptr,
            shape=(camera_height, camera_width, elem_size)
        )

        # Handle different channel formats
        if elem_size == 1:
            # Grayscale - convert to RGB by duplicating channel
            frame_rgb = np.repeat(frame_array, 3, axis=2)
            img = Image.fromarray(frame_rgb, 'RGB')
        elif elem_size == 3:
            # Already RGB
            img = Image.fromarray(frame_array, 'RGB')
        else:
            logger.warning(f"Unexpected element size: {elem_size}, using as-is")
            img = Image.fromarray(frame_array)

        # Save to bytes buffer
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=quality)
        jpeg_bytes = buffer.getvalue()

        return jpeg_bytes

    except Exception as e:
        logger.error(f"Error capturing frame: {e}")
        return None




def generate_frames(fps=10, quality=75):
    """Generator function that yields MJPEG frames"""
    global camera_initialized

    if not camera_initialized:
        logger.error("Camera not initialized")
        return

    frame_delay = 1.0 / fps
    frame_count = 0
    error_count = 0
    max_errors = 10

    logger.info(f"Starting frame generation at {fps} FPS, quality {quality}")

    while True:
        start_time = time.time()

        try:
            frame = get_frame_as_jpeg(quality=quality)

            if frame is not None:
                frame_count += 1
                error_count = 0

                # Yield frame in MJPEG format
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

                if frame_count % 100 == 0:
                    logger.info(f"Streamed {frame_count} frames")

                # Rate limiting
                elapsed = time.time() - start_time
                if elapsed < frame_delay:
                    time.sleep(frame_delay - elapsed)
            else:
                error_count += 1
                logger.warning(f"Failed to get frame ({error_count}/{max_errors})")

                if error_count >= max_errors:
                    logger.error("Too many errors, stopping stream")
                    break

                time.sleep(0.1)

        except Exception as e:
            error_count += 1
            logger.error(f"Error generating frame: {e}")

            if error_count >= max_errors:
                logger.error("Too many errors, stopping stream")
                break

            time.sleep(0.1)


@app.route('/video_feed')
def video_feed():
    """Route that returns the MJPEG stream"""
    return Response(
        generate_frames(fps=app.config.get('FPS', 10),
                       quality=app.config.get('QUALITY', 75)),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@app.route('/')
def index():
    """Main page with embedded video player"""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Wombat Camera Stream</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 20px;
                background-color: #1e1e1e;
                color: #ffffff;
                display: flex;
                flex-direction: column;
                align-items: center;
            }
            h1 {
                color: #4CAF50;
                margin-bottom: 20px;
                text-align: center;
            }
            .container {
                max-width: 1200px;
                width: 100%;
            }
            .video-container {
                background-color: #2d2d2d;
                border-radius: 8px;
                padding: 20px;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
                margin-bottom: 20px;
            }
            img {
                width: 100%;
                height: auto;
                border-radius: 4px;
                display: block;
            }
            .info {
                background-color: #2d2d2d;
                border-radius: 8px;
                padding: 15px;
                margin-top: 20px;
            }
            .info p {
                margin: 5px 0;
            }
            .status {
                display: inline-block;
                width: 10px;
                height: 10px;
                border-radius: 50%;
                background-color: #4CAF50;
                animation: pulse 2s infinite;
                margin-right: 8px;
            }
            @keyframes pulse {
                0%, 100% { opacity: 1; }
                50% { opacity: 0.5; }
            }
            .stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 10px;
                margin-top: 10px;
            }
            .stat-item {
                background-color: #3a3a3a;
                padding: 10px;
                border-radius: 4px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1><span class="status"></span>KIPR Wombat Camera Stream</h1>
            <div class="video-container">
                <img src="{{ url_for('video_feed') }}" alt="Wombat Camera Feed">
            </div>
            <div class="info">
                <p><strong>Stream Information:</strong></p>
                <div class="stats">
                    <div class="stat-item">
                        <strong>Resolution:</strong> {{ width }}x{{ height }}
                    </div>
                    <div class="stat-item">
                        <strong>Target FPS:</strong> {{ fps }}
                    </div>
                    <div class="stat-item">
                        <strong>Quality:</strong> {{ quality }}
                    </div>
                    <div class="stat-item">
                        <strong>Stream URL:</strong> <code>/video_feed</code>
                    </div>
                </div>
                <p style="margin-top: 15px;"><strong>Note:</strong> This stream is running directly on the Wombat controller.</p>
            </div>
        </div>
    </body>
    </html>
    """
    return render_template_string(
        html,
        width=camera_width,
        height=camera_height,
        fps=app.config.get('FPS', 10),
        quality=app.config.get('QUALITY', 75)
    )


@app.route('/status')
def status():
    """Health check endpoint"""
    return {
        "status": "ok" if camera_initialized else "error",
        "camera_initialized": camera_initialized,
        "width": camera_width,
        "height": camera_height,
        "kipr_available": KIPR_AVAILABLE
    }


def main():
    parser = argparse.ArgumentParser(
        description='Stream Wombat camera to web browsers (runs ON the Wombat)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=5000,
        help='Port to run the web server on (default: 5000)'
    )
    parser.add_argument(
        '--host',
        default='0.0.0.0',
        help='Host to bind the web server to (default: 0.0.0.0)'
    )
    parser.add_argument(
        '--fps',
        type=int,
        default=10,
        help='Target frames per second (default: 10, recommended: 5-15)'
    )
    parser.add_argument(
        '--quality',
        type=int,
        default=75,
        help='JPEG quality 1-100 (default: 75, higher = better quality but slower)'
    )
    parser.add_argument(
        '--resolution',
        choices=['low', 'med', 'high', 'default'],
        default='default',
        help='Camera resolution (default uses camera default)'
    )

    args = parser.parse_args()

    if not KIPR_AVAILABLE:
        logger.error("This script must run on a Wombat with the _kipr module available")
        logger.error("Current sys.path: " + str(sys.path))
        return 1

    # Initialize camera
    logger.info(f"Initializing camera at {args.resolution} resolution...")
    resolution = None if args.resolution == 'default' else args.resolution

    if not initialize_camera(resolution):
        logger.error("Failed to initialize camera")
        return 1

    logger.info(f"Camera ready: {camera_width}x{camera_height}")

    # Store config in Flask app
    app.config['FPS'] = args.fps
    app.config['QUALITY'] = args.quality

    logger.info(f"Starting web server on {args.host}:{args.port}")
    logger.info(f"Settings: {args.fps} FPS, quality {args.quality}")
    logger.info(f"Access stream at: http://<wombat-ip>:{args.port}")

    try:
        app.run(host=args.host, port=args.port, threaded=True, debug=False)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        if camera_initialized:
            try:
                kipr.camera_close()
                logger.info("Camera closed")
            except:
                pass

    return 0


if __name__ == '__main__':
    exit(main())
