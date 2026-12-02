import re
from dataclasses import dataclass, replace
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Config:
    duration: float = 300
    resolution: str = "1920x1080"
    fps: int = 30
    bitrate: int = 8_000_000
    output: str = "recordings"
    session: str = "default"
    notes: str = ""
    camera: int = 0
    segments: int = 1  # 0 means unlimited
    reserve_mb: int = 256
    preview: bool = False

    def __post_init__(self):
        if not 0 < self.duration <= 86400:
            raise ValueError("Duration must be between 0 and 86400 seconds")
        if self.resolution not in ("640x480", "1280x720", "1920x1080"):
            raise ValueError("Unsupported resolution")
        if not 1 <= self.fps <= 60 or not 100_000 <= self.bitrate <= 50_000_000:
            raise ValueError("Invalid FPS or bitrate (bits/s)")
        if self.camera < 0 or self.segments < 0 or self.reserve_mb < 1:
            raise ValueError("Invalid camera, segments or reserve")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", self.session):
            raise ValueError("Session: use 1–80 letters, digits, underscores or hyphens")

    @property
    def size(self):
        return tuple(map(int, self.resolution.split("x")))


def load_config(path=None, **overrides):
    data = yaml.safe_load(Path(path).read_text()) if path else {}
    if data is None:
        data = {}
    return replace(Config(**data), **{k: v for k, v in overrides.items() if v is not None})
