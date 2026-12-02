# Architecture

```mermaid
flowchart LR
 GUI --> Recorder
 CLI --> Recorder
 YAML --> Config
 Config --> Recorder
 Recorder --> Backend[CameraBackend protocol]
 Backend --> Pi[Picamera2]
 Backend --> Mock
 Recorder --> Storage
 Recorder --> Metadata
 Recorder --> Monitor
 Recorder --> Lock
 Pi --> Encoder[H264 software]
 Encoder --> Split[SplittableOutput]
 Split --> MP4
```

```mermaid
flowchart TD
 A[Validate configuration] --> B[Acquire camera lock]
 B --> C[Check disk]
 C --> D[Configure camera and start encoder]
 D --> E[Monitor monotonic time and disk]
 E --> F{Stop or final duration?}
 F -->|Yes| G[Stop encoder and close MP4]
 F -->|No| H{Segment duration reached?}
 H -->|No| E
 H -->|Yes| I[Switch output at keyframe]
 I --> J[Write sidecar]
 J --> E
 G --> K[Write sidecar and release camera]
```

```mermaid
stateDiagram-v2
 [*] --> IDLE
 IDLE --> INITIALIZING
 INITIALIZING --> RECORDING
 INITIALIZING --> STOPPING
 INITIALIZING --> ERROR
 RECORDING --> STOPPING
 RECORDING --> ERROR
 STOPPING --> COMPLETED
 STOPPING --> ERROR
 COMPLETED --> [*]
 ERROR --> [*]
```

```mermaid
sequenceDiagram
 participant UI
 participant R as Recorder
 participant C as Camera backend
 participant S as Storage
 UI->>R: run(config)
 R->>S: check space
 R->>C: open/start
 loop Capture
 R->>UI: progress/resources
 end
 UI->>R: request_stop
 R->>C: stop/close
 R->>S: write JSON
 R->>UI: completed
```

```mermaid
flowchart LR
 C[CSI camera always active] --> E[Encoder always active]
 E --> S{Keyframe switch}
 S --> A[MP4 001 closed]
 S --> B[MP4 002 closed]
 S --> D[MP4 003 active]
```

One worker owns camera lifecycle. GUI main thread consumes a queue of at most 64 events, dropping noncritical updates when full; this queue is unrelated to encoded frames. Camera uses six capture buffers. The CLI has no preview. Time control uses monotonic clock; wall timestamps reflect observed software boundaries, including finalization latency. Dependency injection supports a replacement backend. The service has no dependency on Tkinter or argparse.
