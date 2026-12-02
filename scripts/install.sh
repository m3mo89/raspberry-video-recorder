#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $(uname -m) != aarch64 ]] || ! grep -qi raspberry /proc/device-tree/model; then
  echo 'Requires a 64-bit Raspberry Pi OS on Raspberry Pi'; exit 1
fi
cat /etc/os-release
if ! grep -Eq "^ID=(raspbian|debian)$" /etc/os-release; then echo "Unsupported OS"; exit 1; fi
sudo apt update
sudo apt install -y python3-picamera2 python3-venv python3-tk python3-pil.imagetk python3-yaml python3-psutil python3-setuptools python3-wheel ffmpeg rpicam-apps tmux
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
mkdir -p recordings
.venv/bin/python -c 'from picamera2.outputs import PyavOutput, SplittableOutput'
.venv/bin/python -m video_recorder doctor || echo 'Camera not detected or doctor failed; see troubleshooting'
echo 'Run: source .venv/bin/activate; python -m video_recorder gui'
