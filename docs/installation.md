# Installation

Use Raspberry Pi Imager to install current Raspberry Pi OS 64-bit; enable SSH if needed. Power off before attaching the correct 22-pin Pi 5 CSI ribbon adapter. Check camera detection with `rpicam-hello --list-cameras`. If the OV5647 is absent, consult the vendor overlay instructions and verify cabling. Run `scripts/install.sh` from a normal user with sudo access. `python3-picamera2` is supplied by apt; do not install Picamera V1. The installer checks the output API imports. If SplittableOutput is unavailable, update the OS packages from the official repositories; do not mix pip libcamera packages with system packages.

For development on Mac/Linux: create a regular venv, `pip install -e '.[dev]'`, run `pytest`. GUI simulation additionally needs Tk. Uninstall with `scripts/uninstall.sh` (preserves data).
