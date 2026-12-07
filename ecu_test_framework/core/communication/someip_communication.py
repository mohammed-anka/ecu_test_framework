"""Extension point for SOME/IP adapters supplied by a project pack."""

from typing import Protocol


class SomeIpClient(Protocol):
    def call(self, service_id: int, method_id: int, payload: bytes) -> bytes: ...
