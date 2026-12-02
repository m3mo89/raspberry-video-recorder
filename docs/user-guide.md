# User guide

For GUI, activate the venv and run `python -m video_recorder gui` from the desktop. Select camera, resolution, FPS, duration, session, notes, storage and mode. Count mode requires a positive segment count. Preview is optional and appears when recording begins. Start, monitor progress, then stop or let duration expire. The output folder button opens the configured root directory.

For headless operation see README CLI examples. To use systemd as a user service:

```bash
mkdir -p ~/.config/systemd/user
cp systemd/video-recorder.service ~/.config/systemd/user/
# Edit WorkingDirectory, ExecStart and storage path for your installation.
systemctl --user daemon-reload
systemctl --user start video-recorder
journalctl --user -u video-recorder -f
systemctl --user stop video-recorder
```

To keep the user manager running after logout, enable lingering with `sudo loginctl enable-linger "$USER"`. Optionally enable startup with `systemctl --user enable video-recorder`. Ensure storage is mounted before starting; use a system-level unit with explicit mount dependencies if required. A 60-second systemd stop timeout can force termination if the camera stalls. Do not disconnect power during capture.
