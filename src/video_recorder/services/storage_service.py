import shutil
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from ..core.exceptions import DiskSpaceError


def free_bytes(path):
    return shutil.disk_usage(path).free


def check_space(path, config, initial=False):
    need = config.reserve_mb * 1024**2
    if initial:
        need += int(config.duration * config.bitrate / 8 * 1.2)
    if free_bytes(path) < need:
        raise DiskSpaceError(f"Insufficient free space: need {need} bytes")


def session_folder(config):
    folder = (
        Path(config.output).expanduser().resolve()
        / datetime.now().strftime("%Y-%m-%d")
        / config.session
    )
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def video_path(folder, index):
    return folder / f"video_{datetime.now():%Y%m%d_%H%M%S}_{index:03d}_{uuid4().hex[:12]}.mp4"
