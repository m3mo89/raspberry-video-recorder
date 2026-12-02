# Troubleshooting

- No camera: `rpicam-hello --list-cameras`; power off and inspect CSI ribbon, connector and sensor configuration.
- Import error: activate `.venv`, verify system-site-packages and apt package version. Run doctor.
- Camera busy: stop the other recorder or rpicam process. Never remove an active lock file.
- Low disk: use `df -h`, mount larger storage; do not delete research data automatically.
- Overheating/undervoltage: check `vcgencmd measure_temp` and `vcgencmd get_throttled`; use adequate cooling and power. Reduce FPS/resolution or disable preview.
- Invalid MP4: check `ffprobe -v error -show_streams file.mp4`; decode using `ffmpeg -v error -xerror -i file.mp4 -f null -`. A power loss may leave an unrecoverable file.
- GUI via SSH: use local HDMI or remote desktop; plain SSH has no display. Prefer CLI on headless devices.
