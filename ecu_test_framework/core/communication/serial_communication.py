"""Extension point for serial-console adapters."""

from typing import Protocol


class SerialConnection(Protocol):
    def write(self, data: bytes) -> int: ...

    def read(self, size: int = 1) -> bytes: ...

    def close(self) -> None: ...
