import fcntl
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def camera_lock(camera, directory=None):
    root = Path(directory or tempfile.gettempdir())
    path = root / f"raspberry-video-recorder-camera-{camera}.lock"
    fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o666)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError(f"Camera {camera} is already in use") from exc
        yield
    finally:
        os.close(fd)
