import json
import os
import subprocess

import pytest

from video_recorder.camera.picamera_backend import PiCameraBackend
from video_recorder.core.recorder import Recorder, State
from video_recorder.models.config import Config


@pytest.mark.hardware
@pytest.mark.skipif(os.getenv("TEST_CAMERA") != "1", reason="Physical CSI camera required")
def test_real_mp4(tmp_path):
    assert PiCameraBackend.cameras()
    r = Recorder(
        Config(output=str(tmp_path), duration=5, segments=2, resolution="1280x720", fps=25),
        PiCameraBackend(),
    )
    assert r.run() == State.COMPLETED
    files = list(tmp_path.rglob("*.mp4"))
    assert len(files) == 2
    for file in files:
        data = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(file)]
            )
        )
        assert data["streams"][0]["codec_name"] == "h264"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-xerror", "-i", str(file), "-f", "null", "-"], check=True
        )
