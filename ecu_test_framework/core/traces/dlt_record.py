"""DLT recorder integration point; backend is supplied by the test bench."""

from typing import Protocol


class DltRecorder(Protocol):
    def start(self) -> None: ...

    def stop(self) -> str: ...
