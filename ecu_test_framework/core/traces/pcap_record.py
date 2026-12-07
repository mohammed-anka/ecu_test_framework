"""Packet capture integration point; backend is supplied by the test bench."""

from typing import Protocol


class PcapRecorder(Protocol):
    def start(self, interface: str, output_path: str) -> None: ...

    def stop(self) -> None: ...
