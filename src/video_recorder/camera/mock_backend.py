class MockBackend:
    """Test double: writes markers, NOT playable video."""

    model = "mock"
    file = None

    def open(self, config):
        self.config = config
        self.file = None

    def start(self, path):
        self.file = path.open("xb")
        self.file.write(b"MOCK VIDEO - NOT MP4")

    def split(self, path):
        self.stop()
        self.start(path)

    def stop(self):
        if self.file:
            self.file.close()
            self.file = None

    def close(self):
        self.stop()

    def preview(self):
        from PIL import Image

        return Image.new("RGB", (320, 240), "gray")
