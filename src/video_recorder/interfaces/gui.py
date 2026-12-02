import os
import queue
import subprocess
import threading
import tkinter as tk
from dataclasses import replace
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageTk

from ..core.recorder import Recorder


def launch(config, backend_factory):
    root = tk.Tk()
    root.title("Raspberry Video Recorder")
    events = queue.Queue(maxsize=64)
    worker = None
    recorder = None
    closing = False
    fields = {}
    panel = ttk.Frame(root, padding=12)
    panel.pack(fill="both", expand=True)
    try:
        cameras = backend_factory.cameras()
        choices = [str(c.get("Num", i)) for i, c in enumerate(cameras)]
        camera_status = ", ".join(str(c.get("Model", "unknown")) for c in cameras) or "No camera"
    except AttributeError:
        choices, camera_status = ["0"], "Mock camera"
    # Camera libraries can raise backend-specific exceptions during discovery.
    except Exception as exc:  # noqa: BLE001
        choices, camera_status = [], str(exc)
    specs = [
        ("camera", config.camera, choices),
        ("minutes", int(config.duration // 60), None),
        ("seconds", config.duration % 60, None),
        ("resolution", config.resolution, ["640x480", "1280x720", "1920x1080"]),
        ("fps", config.fps, ["15", "24", "25", "30", "60"]),
        ("bitrate", config.bitrate, None),
        ("output", config.output, None),
        ("session", config.session, None),
        ("notes", config.notes, None),
        (
            "mode",
            "single" if config.segments == 1 else "continuous" if config.segments == 0 else "count",
            ["single", "continuous", "count"],
        ),
        ("segments", max(1, config.segments), None),
    ]
    for i, (key, value, options) in enumerate(specs):
        ttk.Label(panel, text=key).grid(row=i, column=0, sticky="w")
        var = tk.StringVar(value=str(value))
        fields[key] = var
        widget = (
            ttk.Combobox(panel, textvariable=var, values=options, state="readonly")
            if options is not None
            else ttk.Entry(panel, textvariable=var)
        )
        widget.grid(row=i, column=1, sticky="ew")
    ttk.Button(
        panel,
        text="Browse",
        command=lambda: fields["output"].set(filedialog.askdirectory() or fields["output"].get()),
    ).grid(row=6, column=2)
    preview = tk.BooleanVar(value=True)
    ttk.Checkbutton(panel, text="Preview during recording", variable=preview).grid(
        row=11, column=0, columnspan=2
    )
    image_label = ttk.Label(panel)
    image_label.grid(row=0, column=3, rowspan=10, padx=12)
    status = tk.StringVar(value=camera_status)
    timer = tk.StringVar(value="Elapsed 0 | Remaining 0")
    disk = tk.StringVar(value="Disk: —")
    ttk.Label(panel, textvariable=status).grid(row=13, column=0, columnspan=4, sticky="w")
    ttk.Label(panel, textvariable=timer).grid(row=14, column=0, columnspan=4, sticky="w")
    ttk.Label(panel, textvariable=disk).grid(row=15, column=0, columnspan=4, sticky="w")
    progress = ttk.Progressbar(panel, maximum=100)
    progress.grid(row=16, column=0, columnspan=4, sticky="ew")
    log = tk.Text(panel, height=8, width=75)
    log.grid(row=17, column=0, columnspan=4, sticky="nsew")
    panel.columnconfigure(1, weight=1)
    panel.rowconfigure(17, weight=1)

    def notify(event):
        try:
            events.put_nowait(event)
        except queue.Full:
            if "error" in event or "elapsed" not in event and "image" not in event:
                try:
                    events.get_nowait()
                    events.put_nowait(event)
                except (queue.Empty, queue.Full):
                    pass

    def start():
        nonlocal worker, recorder
        if worker and worker.is_alive():
            return
        try:
            v = {k: x.get() for k, x in fields.items()}
            minutes, seconds = int(v["minutes"]), float(v["seconds"])
            if minutes < 0 or not 0 <= seconds < 60:
                raise ValueError("Invalid minutes/seconds")
            segments = (
                0
                if v["mode"] == "continuous"
                else int(v["segments"])
                if v["mode"] == "count"
                else 1
            )
            if v["mode"] == "count" and segments < 1:
                raise ValueError("Segment count must be positive")
            c = replace(
                config,
                duration=minutes * 60 + seconds,
                camera=int(v["camera"]),
                resolution=v["resolution"],
                fps=int(v["fps"]),
                bitrate=int(v["bitrate"]),
                output=v["output"],
                session=v["session"],
                notes=v["notes"],
                segments=segments,
                preview=preview.get(),
            )
            recorder = Recorder(c, backend_factory(), notify)
            worker = threading.Thread(target=recorder.run)
            worker.start()
            start_button.configure(state="disabled")
        # Keep configuration and backend setup failures inside the GUI event loop.
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Configuration", str(exc))

    def stop():
        if recorder:
            recorder.request_stop()

    def open_folder():
        path = Path(fields["output"].get()).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.Popen(["open" if os.uname().sysname == "Darwin" else "xdg-open", str(path)])
        except OSError as exc:
            messagebox.showerror("Folder", str(exc))

    def poll():
        try:
            while True:
                e = events.get_nowait()
                status.set(f"{camera_status} | {e['state']} | Videos: {e['count']}")
                if "elapsed" in e:
                    timer.set(f"Elapsed {e['elapsed']:.1f}s | Remaining {e['remaining']:.1f}s")
                    progress["value"] = 100 * min(1, e["elapsed"] / recorder.config.duration)
                elif "image" in e and e["image"] is not None:
                    photo = ImageTk.PhotoImage(e["image"])
                    image_label.configure(image=photo)
                    image_label.image = photo
                elif "resources" in e:
                    r = e["resources"]
                    disk.set(
                        f"Disk: {r['free_bytes'] / 1024**3:.2f} GiB | CPU: {r['cpu_percent']}% | RAM: {r['ram_percent']}% | Temp: {r['temperature_c']} C | {r['power']}"
                    )
                else:
                    log.insert("end", str(e) + "\n")
                    if int(log.index("end-1c").split(".")[0]) > 500:
                        log.delete("1.0", "100.0")
                    log.see("end")
        except queue.Empty:
            pass
        if not worker or not worker.is_alive():
            start_button.configure(state="normal")
            if closing:
                root.destroy()
                return
        root.after(100, poll)

    def close():
        nonlocal closing
        closing = True
        stop()

    start_button = ttk.Button(panel, text="Start", command=start)
    start_button.grid(row=12, column=0)
    ttk.Button(panel, text="Stop", command=stop).grid(row=12, column=1)
    ttk.Button(panel, text="Open folder", command=open_folder).grid(row=12, column=2)
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(100, poll)
    root.mainloop()
