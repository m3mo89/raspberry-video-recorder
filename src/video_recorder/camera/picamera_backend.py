class PiCameraBackend:
    def __init__(self):
        self.camera = None
        self.active = False
        self.model = "unknown"

    @staticmethod
    def cameras():
        from picamera2 import Picamera2

        return Picamera2.global_camera_info()

    def open(self, config):
        from picamera2 import Picamera2
        from picamera2.encoders import H264Encoder
        from picamera2.outputs import PyavOutput, SplittableOutput

        self.camera = Picamera2(config.camera)
        self.model = self.camera.camera_properties.get("Model", "unknown")
        if not any(
            m["fps"] >= config.fps
            and m["size"][0] >= config.size[0]
            and m["size"][1] >= config.size[1]
            for m in self.camera.sensor_modes
        ):
            raise ValueError("Requested sensor resolution/FPS not supported; lower settings")
        options = {
            "main": {"size": config.size, "format": "YUV420"},
            "controls": {"FrameRate": float(config.fps)},
            "buffer_count": 6,
        }
        if config.preview:
            # The GUI consumes a PIL image, so let the ISP produce an RGB preview
            # instead of exposing the planar YUV420 buffer to the UI layer.
            options["lores"] = {"size": (320, 240), "format": "RGB888"}
        self.camera.configure(self.camera.create_video_configuration(**options))
        self.encoder = H264Encoder(
            bitrate=config.bitrate, repeat=True, iperiod=config.fps, framerate=config.fps
        )
        self.output_type = PyavOutput
        self.split_type = SplittableOutput
        self.preview_enabled = config.preview

    def start(self, path):
        self.output = self.split_type(self.output_type(str(path)))
        self.camera.start_recording(self.encoder, self.output)
        self.active = True

    def split(self, path):
        self.output.split_output(self.output_type(str(path)))

    def stop(self):
        if self.active:
            self.active = False
            self.camera.stop_recording()

    def close(self):
        if self.camera is not None:
            try:
                self.stop()
            finally:
                self.camera.close()
                self.camera = None

    def preview(self):
        if not self.preview_enabled:
            return None
        # Picamera2 handles the configured pixel format and returns a PIL image.
        # Slicing a YUV420 array here would retain only its luminance plane.
        return self.camera.capture_image("lores")
