# Raspberry Video Recorder

Offline CSI video acquisition for Raspberry Pi 5, intended for scientific collection of bovine behavior video. No AI inference or cloud services. MIT licensed.

## Installation

On Raspberry Pi OS 64-bit (Bookworm or newer, with updated Picamera2 providing `SplittableOutput` and `PyavOutput`), connect the CSI camera while powered off, then:

```bash
git clone <URL_DEL_REPOSITORIO>
cd raspberry-video-recorder
chmod +x scripts/install.sh
./scripts/install.sh
source .venv/bin/activate
python -m video_recorder doctor
```

The installer uses apt and a virtual environment with system-site-packages; no sudo pip. Internet is needed for installation only. Requires Pi 5, OV5647 or Camera Module 3, adequate cooling and power, microSD/SSD/USB storage. HDMI is optional. A desktop session is needed only for Tkinter.

## Usage

```bash
python -m video_recorder gui
python -m video_recorder cameras
python -m video_recorder record --duration 300
python -m video_recorder record --minutes 10
python -m video_recorder record --minutes 5 --resolution 1920x1080 --fps 30
python -m video_recorder record --minutes 5 --continuous
python -m video_recorder record --minutes 5 --segments 12
python -m video_recorder record --minutes 5 --session rancho_01 --output /mnt/storage/videos
python -m video_recorder --config config/default.yaml record
python -m video_recorder --help
```

Defaults: 300 seconds, 1080p30, 8 Mbps, one segment. Config YAML is optional; CLI overrides it. `--bitrate` is bits/s, `--camera` is the enumerated index, `--reserve-mb` is MiB. Lower resolution/FPS if unsupported; no silent downgrade. The GUI has matching controls, progress per segment, elapsed/remaining, resource readings and messages. Preview is grayscale during recording only, and can be disabled before starting. Stop or close the GUI to finalize. Ctrl+C/SIGTERM request a graceful stop on CLI.

## Storage and long recordings

Use a mounted SSD with enough space and a reliable power supply. At 8 Mbps, five minutes is approximately 300 MB and one hour 3.6 GB, excluding overhead and bitrate variation. Verify the mount with `findmnt /mnt/storage` before recording. The program does not verify that a named mountpoint is actually mounted. Reserve defaults to 256 MiB; before each segment, estimated size plus 20% and reserve must be available. During capture, check reserve about once per second. No automatic deletion.

Files are grouped by local date and session, with unique names and JSON sidecars. Each invocation has its own `session_<uuid>.json` so repeat sessions do not overwrite metadata. Timestamps include UTC offsets; durations are monotonic wall-clock estimates, not media PTS. Effective FPS and dropped frames are null (not instrumented). Use ffprobe to measure media duration and frame rates after capture. Mock files are not playable and are explicitly marked simulated. Partial files may remain after errors; do not treat them as valid until decoded.

## SSH

```bash
ssh user@raspberrypi.local
cd raspberry-video-recorder
source .venv/bin/activate
tmux new -s capture
python -m video_recorder record --continuous --minutes 5 --session rancho_01
```

Detach with Ctrl+B then D; reconnect using `tmux attach -t capture`. Stop with Ctrl+C inside tmux. See the user guide for systemd. A per-camera advisory flock blocks other instances of this program; it does not coordinate external camera applications or different lock directories/users.

## Architecture and tests

GUI and CLI share Recorder; camera backend is injected. The Picamera2 encoder runs continuously across segments, with `SplittableOutput` switching MP4 outputs on keyframes. Raspberry Pi 5 encodes H.264 in software, so performance needs on-device measurement. No full video is buffered in RAM. Preview uses a small low-resolution stream and bounded GUI queue.

```bash
python -m pip install -e '.[dev]'
pytest -m 'not hardware'
ruff check .
ruff format .
# On Raspberry Pi only:
TEST_CAMERA=1 pytest -m hardware -v
```

See [architecture](docs/architecture.md), [installation](docs/installation.md), [user guide](docs/user-guide.md), [troubleshooting](docs/troubleshooting.md), and [validation](docs/validation.md).

## Limitations

Physical capture, sensor modes, GUI display, sustained thermal performance and actual segment continuity require validation on a Pi. Segment boundaries can shift by a GOP and encoder/muxer latency. The upstream split call waits for a keyframe and has no timeout; if the encoder stalls, graceful stop can be delayed. Power failure or forced termination can corrupt the current MP4. The reserve is advisory, not a filesystem quota. No guarantee of zero dropped frames. Preview is not an idle camera view. Linux/macOS test backend only; real camera is Linux Raspberry Pi OS. 

References: [Picamera2](https://github.com/raspberrypi/picamera2), [camera software](https://www.raspberrypi.com/documentation/accessories/camera-software.html).
