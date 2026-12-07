"""Extension point for SOME/IP Service Discovery adapters."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ServiceOffer:
    service_id: int
    instance_id: int
    major_version: int
    minor_version: int
    endpoint: tuple[str, int]
