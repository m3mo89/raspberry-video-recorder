import subprocess
from pathlib import Path

import psutil

from .storage_service import free_bytes


def resources(path):
    try:
        temperature = float(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
    except (OSError, ValueError):
        temperature = None
    try:
        power = subprocess.check_output(["vcgencmd", "get_throttled"], timeout=1, text=True).strip()
    except (OSError, subprocess.SubprocessError):
        power = None
    return {
        "cpu_percent": psutil.cpu_percent(),
        "ram_percent": psutil.virtual_memory().percent,
        "temperature_c": temperature,
        "free_bytes": free_bytes(path),
        "power": power,
    }
