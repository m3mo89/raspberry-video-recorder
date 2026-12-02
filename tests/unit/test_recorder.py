import json

import pytest

from video_recorder.camera.mock_backend import MockBackend
from video_recorder.camera.picamera_backend import PiCameraBackend
from video_recorder.core.recorder import Recorder, State
from video_recorder.interfaces.cli import main
from video_recorder.models.config import Config, load_config
from video_recorder.services.camera_lock import camera_lock
from video_recorder.services.storage_service import check_space, video_path


def config(tmp_path, **kw):
    return Config(output=str(tmp_path), duration=0.12, **kw)


@pytest.mark.parametrize(
    "kw",
    [
        {"duration": 0},
        {"fps": 0},
        {"session": "../bad"},
        {"resolution": "bad"},
        {"segments": -1},
        {"bitrate": 0},
    ],
)
def test_invalid(kw):
    with pytest.raises(ValueError):
        Config(**kw)


def test_yaml(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text("duration: 10\nfps: 25\n")
    assert load_config(p, duration=20).duration == 20
    assert load_config(p).fps == 25


def test_names(tmp_path):
    assert video_path(tmp_path, 1) != video_path(tmp_path, 1)


def test_segments(tmp_path):
    r = Recorder(config(tmp_path, segments=3), MockBackend())
    assert r.run() == State.COMPLETED
    files = list(tmp_path.rglob("video*.json"))
    assert len(files) == 3
    data = [json.loads(p.read_text()) for p in files]
    assert {x["segment"] for x in data} == {1, 2, 3}
    assert all(x["effective_fps"] is None and x["simulated"] for x in data)
    assert all(x["actual_duration_s"] >= 0.12 for x in data)


def test_stop(tmp_path):
    recorder = None

    def stop_when_recording(event):
        if event["state"] == State.RECORDING.value:
            recorder.request_stop()

    recorder = Recorder(config(tmp_path, segments=0), MockBackend(), stop_when_recording)
    assert recorder.run() == State.COMPLETED
    assert recorder.count == 1
    metadata = json.loads(next(tmp_path.rglob("video*.json")).read_text())
    assert metadata["status"] == "stopped"


def test_picamera_preview_uses_image_conversion():
    expected = object()

    class Camera:
        def capture_image(self, stream):
            assert stream == "lores"
            return expected

    backend = PiCameraBackend()
    backend.camera = Camera()
    backend.preview_enabled = True

    assert backend.preview() is expected


def test_state(tmp_path):
    r = Recorder(config(tmp_path), MockBackend())
    with pytest.raises(RuntimeError):
        r.transition(State.RECORDING)


def test_disk(tmp_path, monkeypatch):
    monkeypatch.setattr("video_recorder.services.storage_service.free_bytes", lambda _: 0)
    with pytest.raises(RuntimeError):
        check_space(tmp_path, config(tmp_path), True)
    assert Recorder(config(tmp_path), MockBackend()).run() == State.ERROR


def test_lock(tmp_path):
    with camera_lock(99, tmp_path), pytest.raises(RuntimeError), camera_lock(99, tmp_path):
        pass
    with camera_lock(99, tmp_path):
        pass


def test_backend_error(tmp_path):
    class Broken(MockBackend):
        def start(self, path):
            raise RuntimeError("broken")

    r = Recorder(config(tmp_path), Broken())
    assert r.run() == State.ERROR
    assert r.error == "broken"


def test_cli_minutes(tmp_path):
    assert main(["record", "--minutes", ".002", "--output", str(tmp_path), "--mock"]) == 0
    data = json.loads(next(tmp_path.rglob("video*.json")).read_text())
    assert data["requested_duration_s"] == 0.12
