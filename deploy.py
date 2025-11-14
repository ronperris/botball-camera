#!/usr/bin/env python3
"""
Deploy Camera Streamer to Wombat Controller

Manages deployment, starting, stopping, and monitoring of the camera
stream server on a KIPR Wombat robotics controller.
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path


class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'


def print_header():
    print(f"{Colors.BLUE}")
    print("=" * 42)
    print("  Deploy Camera Streamer to Wombat")
    print("=" * 42)
    print(f"{Colors.NC}")


def print_success(msg):
    print(f"{Colors.GREEN}✓{Colors.NC} {msg}")


def print_error(msg):
    print(f"{Colors.RED}✗{Colors.NC} {msg}")


def print_warning(msg):
    print(f"{Colors.YELLOW}⚠{Colors.NC} {msg}")


def print_info(msg):
    print(f"{Colors.BLUE}ℹ{Colors.NC} {msg}")


def ssh_cmd(wombat_ip, user, port, cmd):
    """Execute SSH command on Wombat"""
    full_cmd = ["ssh", "-p", str(port), f"{user}@{wombat_ip}", cmd]
    return subprocess.run(full_cmd, capture_output=True, text=True)


def scp_cmd(wombat_ip, user, port, local_file, remote_path):
    """Copy file to Wombat via SCP"""
    full_cmd = ["scp", "-P", str(port), local_file, f"{user}@{wombat_ip}:{remote_path}"]
    return subprocess.run(full_cmd, capture_output=True)


def get_install_dir(user):
    """Get installation directory based on user"""
    return f"/home/{user}/camera-stream" if user != "root" else "/root/camera-stream"


def cmd_deploy(args):
    """Deploy files to Wombat and install dependencies"""
    install_dir = get_install_dir(args.user)

    print_header()
    print_info(f"Deploying to Wombat at {args.wombat_ip}...")
    print_info(f"User: {args.user}")
    print_info(f"Install directory: {install_dir}")
    print()

    # Check if files exist
    if not Path("server.py").exists():
        print_error("server.py not found in current directory")
        return 1

    # Test SSH connection
    print_info("Testing SSH connection...")
    result = ssh_cmd(args.wombat_ip, args.user, args.port, "echo 'Connected'")
    if result.returncode != 0:
        print_error("Cannot connect to Wombat via SSH")
        print_info("Make sure:")
        print_info("  1. Wombat is powered on")
        print_info(f"  2. You can ping {args.wombat_ip}")
        print_info("  3. SSH is enabled on the Wombat")
        print_info(f"  4. User '{args.user}' exists and you have credentials")
        return 1
    print_success("SSH connection successful")

    # Create installation directory
    print_info("Creating installation directory...")
    ssh_cmd(args.wombat_ip, args.user, args.port, f"mkdir -p {install_dir}")
    print_success(f"Directory created: {install_dir}")

    # Copy files
    print_info("Copying files to Wombat...")
    scp_cmd(args.wombat_ip, args.user, args.port, "server.py", f"{install_dir}/")
    scp_cmd(args.wombat_ip, args.user, args.port, "requirements.txt", f"{install_dir}/")
    print_success("Files copied")

    # Install dependencies
    print_info("Installing Python dependencies on Wombat...")
    print_warning("This may take several minutes...")

    install_script = f"""
        cd {install_dir}
        SUDO_CMD=""
        if [ "$(id -u)" != "0" ]; then
            SUDO_CMD="sudo"
        fi
        if ! command -v pip3 &> /dev/null; then
            echo "Installing pip..."
            $SUDO_CMD python3 -m ensurepip --upgrade || $SUDO_CMD apt-get install -y python3-pip
        fi
        pip3 install --user -r requirements.txt 2>/dev/null || $SUDO_CMD pip3 install -r requirements.txt
    """

    result = ssh_cmd(args.wombat_ip, args.user, args.port, install_script)
    if result.returncode == 0:
        print_success("Dependencies installed")
    else:
        print_warning("Some dependencies may have failed to install")
        print_info("You may need to install them manually on the Wombat")

    # Make executable
    ssh_cmd(args.wombat_ip, args.user, args.port, f"chmod +x {install_dir}/server.py")

    print()
    print_success("Deployment complete!")
    print()
    print_info("Next steps:")
    print(f"  1. Start the server: ./deploy.py start --wombat-ip {args.wombat_ip}")
    print(f"  2. Access stream at: http://{args.wombat_ip}:5000")
    return 0


def cmd_start(args):
    """Start the camera stream server on Wombat"""
    install_dir = get_install_dir(args.user)

    print_header()
    print_info("Starting camera stream server on Wombat...")

    # Check if already running
    result = ssh_cmd(args.wombat_ip, args.user, args.port, "pgrep -f server.py")
    if result.returncode == 0:
        print_warning("Server appears to already be running")
        response = input("Stop and restart? (y/N): ").strip().lower()
        if response == 'y':
            cmd_stop(args)
        else:
            return 0

    # Start server in background
    print_info("Starting server...")
    start_script = f"""
        cd {install_dir}
        nohup python3 server.py --port 5000 --fps 10 --quality 75 > stream.log 2>&1 &
        echo $! > stream.pid
    """
    ssh_cmd(args.wombat_ip, args.user, args.port, start_script)

    time.sleep(2)

    # Check if started
    result = ssh_cmd(args.wombat_ip, args.user, args.port, "pgrep -f server.py")
    if result.returncode == 0:
        print_success("Server started")
        print()
        print_info(f"Access the stream at: http://{args.wombat_ip}:5000")
        print_info(f"View logs: ./deploy.py logs --wombat-ip {args.wombat_ip}")
        return 0
    else:
        print_error("Server failed to start")
        print_info(f"Check logs with: ./deploy.py logs --wombat-ip {args.wombat_ip}")
        return 1


def cmd_stop(args):
    """Stop the camera stream server"""
    install_dir = get_install_dir(args.user)

    print_header()
    print_info("Stopping camera stream server...")

    stop_script = f"""
        if [ -f {install_dir}/stream.pid ]; then
            kill $(cat {install_dir}/stream.pid) 2>/dev/null || true
            rm {install_dir}/stream.pid
        fi
        pkill -f server.py || true
    """
    ssh_cmd(args.wombat_ip, args.user, args.port, stop_script)

    print_success("Server stopped")
    return 0


def cmd_status(args):
    """Check if server is running"""
    install_dir = get_install_dir(args.user)

    print_header()
    print_info("Checking server status on Wombat...")
    print()

    result = ssh_cmd(args.wombat_ip, args.user, args.port, "pgrep -f server.py")
    if result.returncode == 0:
        print_success("Server is running")
        pid = result.stdout.strip()
        print(f"  PID: {pid}")
        print(f"  URL: http://{args.wombat_ip}:5000")
        print(f"  Install dir: {install_dir}")
    else:
        print_warning("Server is not running")

    return 0


def cmd_logs(args):
    """View server logs"""
    install_dir = get_install_dir(args.user)

    print_header()
    print_info("Fetching logs from Wombat...")
    print()

    result = ssh_cmd(args.wombat_ip, args.user, args.port, f"tail -n 50 {install_dir}/stream.log 2>/dev/null || echo 'No logs found'")
    print(result.stdout)
    return 0


def cmd_clean(args):
    """Remove installation from Wombat"""
    install_dir = get_install_dir(args.user)

    print_header()
    print_warning("This will remove the installation from the Wombat")
    response = input("Continue? (y/N): ").strip().lower()

    if response != 'y':
        print_info("Cancelled")
        return 0

    print_info("Stopping server...")
    cmd_stop(args)

    print_info("Removing files...")
    ssh_cmd(args.wombat_ip, args.user, args.port, f"rm -rf {install_dir}")

    print_success("Installation removed")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Deploy and manage camera streamer on KIPR Wombat"
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Common arguments for all commands
    def add_common_args(subparser):
        subparser.add_argument('--wombat-ip', required=True, help='Wombat IP address')
        subparser.add_argument('--user', default='kipr', help='SSH user (default: kipr)')
        subparser.add_argument('--port', type=int, default=22, help='SSH port (default: 22)')

    # Deploy command
    deploy_parser = subparsers.add_parser('deploy', help='Deploy files to Wombat')
    add_common_args(deploy_parser)

    # Start command
    start_parser = subparsers.add_parser('start', help='Start the server')
    add_common_args(start_parser)

    # Stop command
    stop_parser = subparsers.add_parser('stop', help='Stop the server')
    add_common_args(stop_parser)

    # Status command
    status_parser = subparsers.add_parser('status', help='Check server status')
    add_common_args(status_parser)

    # Logs command
    logs_parser = subparsers.add_parser('logs', help='View server logs')
    add_common_args(logs_parser)

    # Clean command
    clean_parser = subparsers.add_parser('clean', help='Remove installation')
    add_common_args(clean_parser)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Check if in correct directory
    if args.command == 'deploy' and not Path("server.py").exists():
        print_error("Please run this script from the botball-camera directory")
        return 1

    # Execute command
    commands = {
        'deploy': cmd_deploy,
        'start': cmd_start,
        'stop': cmd_stop,
        'status': cmd_status,
        'logs': cmd_logs,
        'clean': cmd_clean,
    }

    return commands[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
