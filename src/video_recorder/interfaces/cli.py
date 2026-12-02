import argparse
import json
import logging
import signal
import sys

from ..camera.mock_backend import MockBackend
from ..camera.picamera_backend import PiCameraBackend
from ..core.recorder import Recorder, State
from ..models.config import load_config


def parser():
    p = argparse.ArgumentParser(description="CSI video recorder")
    p.add_argument("--config")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("record")
    d = r.add_mutually_exclusive_group()
    d.add_argument("--duration", type=float)
    d.add_argument("--minutes", type=float)
    m = r.add_mutually_exclusive_group()
    m.add_argument("--continuous", action="store_true")
    m.add_argument("--segments", type=int)
    for key in ("fps", "bitrate", "camera", "reserve-mb"):
        r.add_argument("--" + key, type=int)
    for key in ("resolution", "output", "session", "notes"):
        r.add_argument("--" + key)
    r.add_argument("--mock", action="store_true", help="Test only; produces invalid MP4 markers")
    sub.add_parser("gui").add_argument("--mock", action="store_true")
    sub.add_parser("cameras")
    sub.add_parser("doctor")
    return p


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parser().parse_args(argv)
    try:
        if args.command in ("cameras", "doctor"):
            cameras = PiCameraBackend.cameras()
            print(json.dumps(cameras, indent=2, default=str))
            if args.command == "doctor":
                from picamera2.outputs import PyavOutput, SplittableOutput  # noqa: F401

                from ..services.monitoring_service import resources

                print(json.dumps(resources("."), indent=2))
                return 0 if cameras else 1
            return 0
        backend = MockBackend if args.mock else PiCameraBackend
        if args.command == "gui":
            from .gui import launch

            launch(load_config(args.config), backend)
            return 0
        values = vars(args).copy()
        for key in ("command", "config", "mock", "minutes", "continuous"):
            values.pop(key)
        if args.minutes is not None:
            values["duration"] = args.minutes * 60
        if args.continuous:
            values["segments"] = 0
        elif args.segments is not None and args.segments < 1:
            raise ValueError("--segments must be positive; use --continuous for unlimited")
        values["preview"] = False
        config = load_config(args.config, **values)

        def notify(event):
            if "elapsed" in event:
                if int(event["elapsed"] * 20) % 20 == 0:
                    print(
                        f"\rElapsed {event['elapsed']:.1f}s | Remaining {event['remaining']:.1f}s",
                        end="",
                        flush=True,
                    )
            else:
                print("\n" + json.dumps(event, default=str), flush=True)

        recorder = Recorder(config, backend(), notify)
        previous = {
            s: signal.signal(s, lambda *_: recorder.request_stop())
            for s in (signal.SIGINT, signal.SIGTERM)
        }
        try:
            return 0 if recorder.run() == State.COMPLETED else 1
        finally:
            for s, handler in previous.items():
                signal.signal(s, handler)
    # This is the command-line boundary: present backend and runtime failures cleanly.
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1
