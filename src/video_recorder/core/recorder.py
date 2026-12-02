import logging
import socket
import threading
import time
from dataclasses import asdict
from datetime import datetime
from uuid import uuid4

from ..services.camera_lock import camera_lock
from ..services.metadata_service import write_json
from ..services.monitoring_service import resources
from ..services.storage_service import check_space, session_folder, video_path
from .recording_state import TRANSITIONS, State

logger = logging.getLogger(__name__)


class Recorder:
    def __init__(self, config, backend, notify=lambda event: None, clock=time.monotonic):
        self.config = config
        self.backend = backend
        self.notify = notify
        self.clock = clock
        self.stop_event = threading.Event()
        self.state = State.IDLE
        self.count = 0
        self.error = None
        self.run_id = str(uuid4())

    def emit(self, **data):
        self.notify({"state": self.state.value, "count": self.count, **data})

    def transition(self, state):
        if state not in TRANSITIONS[self.state]:
            raise RuntimeError(f"Invalid transition {self.state} -> {state}")
        self.state = state
        self.emit()

    def request_stop(self):
        self.stop_event.set()

    def finish(self, path, wall, start, end, status, index, end_wall):
        c = self.config
        self.count += 1
        write_json(
            path.with_suffix(".json"),
            {
                "recording_id": str(uuid4()),
                "session_id": c.session,
                "run_id": self.run_id,
                "started_at": wall.isoformat(),
                "ended_at": end_wall.isoformat(),
                "timezone": str(wall.tzinfo),
                "requested_duration_s": c.duration,
                "actual_duration_s": end - start,
                "duration_basis": "monotonic wall elapsed",
                "camera_model": self.backend.model,
                "resolution": c.resolution,
                "configured_fps": c.fps,
                "effective_fps": None,
                "dropped_frames": None,
                "bitrate_bps": c.bitrate,
                "size_bytes": path.stat().st_size,
                "segment": index,
                "status": status,
                "notes": c.notes,
                "device_id": socket.gethostname(),
                "simulated": self.backend.model == "mock",
            },
        )
        self.emit(file=str(path))

    def run(self):
        c = self.config
        path = None
        try:
            self.transition(State.INITIALIZING)
            folder = session_folder(c)
            with camera_lock(c.camera):
                try:
                    check_space(folder, c, True)
                    write_json(
                        folder / f"session_{self.run_id}.json",
                        {
                            "run_id": self.run_id,
                            "config": asdict(c),
                            "started_at": datetime.now().astimezone().isoformat(),
                        },
                    )
                    if self.stop_event.is_set():
                        self.transition(State.STOPPING)
                    else:
                        self.backend.open(c)
                        index = 1
                        candidate = video_path(folder, index)
                        self.backend.start(candidate)
                        path = candidate
                        start, wall = self.clock(), datetime.now().astimezone()
                        self.transition(State.RECORDING)
                        last_monitor = -float("inf")
                        last_preview = -float("inf")
                        while True:
                            now = self.clock()
                            if now - last_monitor >= 1:
                                check_space(folder, c)
                                self.emit(resources=resources(folder))
                                last_monitor = now
                            if c.preview and now - last_preview >= 0.25:
                                self.emit(image=self.backend.preview())
                                last_preview = now
                            elapsed = self.clock() - start
                            self.emit(elapsed=elapsed, remaining=max(0, c.duration - elapsed))
                            stopped = self.stop_event.is_set()
                            if stopped or elapsed >= c.duration:
                                final = stopped or (c.segments != 0 and index >= c.segments)
                                if final:
                                    self.transition(State.STOPPING)
                                    self.backend.stop()
                                    self.finish(
                                        path,
                                        wall,
                                        start,
                                        self.clock(),
                                        "stopped" if stopped else "completed",
                                        index,
                                        datetime.now().astimezone(),
                                    )
                                    path = None
                                    break
                                check_space(folder, c, True)
                                candidate = video_path(folder, index + 1)
                                self.backend.split(candidate)
                                boundary, boundary_wall = self.clock(), datetime.now().astimezone()
                                old_path, old_wall, old_start = path, wall, start
                                path, start, wall = candidate, boundary, boundary_wall
                                index += 1
                                self.finish(
                                    old_path,
                                    old_wall,
                                    old_start,
                                    boundary,
                                    "completed",
                                    index - 1,
                                    boundary_wall,
                                )
                            self.stop_event.wait(0.05)
                except Exception:
                    if path is not None:
                        try:
                            self.backend.stop()
                            self.finish(
                                path,
                                wall,
                                start,
                                self.clock(),
                                "error",
                                index,
                                datetime.now().astimezone(),
                            )
                        except Exception:
                            logger.exception("Could not finalize failed segment")
                    raise
                finally:
                    self.backend.close()
            self.transition(State.COMPLETED)
        except Exception as exc:
            self.error = str(exc)
            logger.exception("Recording failed")
            self.transition(State.ERROR)
            self.emit(error=self.error)
        return self.state
