# Validation

Local Linux environment: 15 pytest cases passed, 1 hardware test skipped. No physical Raspberry Pi was available. Ruff was not installed and package installation was unavailable; CI includes lint and formatting commands but was not executed. GUI display was not exercised.

On target: run doctor; perform a 5-second 720p25 test, then the opt-in hardware test (requires pytest and ffmpeg), then a 300-second 1080p30 capture. Verify all files decode, compare media duration with JSON elapsed time, test Ctrl+C/SIGTERM, SSH disconnect with tmux, 12 segments, low disk using a disposable test filesystem, thermal/power readings and actual sustained frame rate. Check both sensor models independently. Record actual metrics rather than assuming no losses.
