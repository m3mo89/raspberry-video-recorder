from enum import Enum


class State(str, Enum):
    IDLE = "IDLE"
    INITIALIZING = "INITIALIZING"
    RECORDING = "RECORDING"
    STOPPING = "STOPPING"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


TRANSITIONS = {
    State.IDLE: {State.INITIALIZING},
    State.INITIALIZING: {State.RECORDING, State.STOPPING, State.ERROR},
    State.RECORDING: {State.STOPPING, State.ERROR},
    State.STOPPING: {State.COMPLETED, State.ERROR},
    State.COMPLETED: set(),
    State.ERROR: set(),
}
