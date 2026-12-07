"""Explicit access policy for tests that may interact with real ECUs."""

from dataclasses import dataclass
from enum import Enum


class AccessMode(str, Enum):
    OBSERVE = "observe"
    SIMULATED_WRITE = "simulated-write"
    CONTROLLED_WRITE = "controlled-write"


class SafetyViolation(PermissionError):
    """Raised when an operation exceeds the configured access policy."""


@dataclass(frozen=True, slots=True)
class SafetyPolicy:
    mode: AccessMode = AccessMode.OBSERVE
    approved_services: frozenset[int] = frozenset()
    read_only_services: frozenset[int] = frozenset({0x19, 0x22, 0x23, 0x24, 0x3E})
    vehicle_id: str | None = None
    change_ticket: str | None = None

    def authorize_uds(self, service_id: int, *, simulated: bool) -> None:
        if not 0 <= service_id <= 0xFF:
            raise SafetyViolation("UDS service ID must be one byte")
        if service_id < 0x10:
            raise SafetyViolation("UDS service ID is reserved")
        if self.mode is AccessMode.OBSERVE and service_id not in self.read_only_services:
            raise SafetyViolation(f"service 0x{service_id:02X} is not allowlisted for observe mode")
        if self.mode is AccessMode.SIMULATED_WRITE and not simulated:
            raise SafetyViolation("simulated-write policy cannot authorize a physical ECU")
        if self.mode is AccessMode.CONTROLLED_WRITE:
            if not self.vehicle_id or not self.change_ticket:
                raise SafetyViolation("controlled-write requires vehicle_id and change_ticket")
            if service_id not in self.approved_services:
                raise SafetyViolation(f"service 0x{service_id:02X} is not in approved_services")

    def authorize_can_transmit(self, *, simulated: bool) -> None:
        if self.mode is AccessMode.OBSERVE:
            raise SafetyViolation("CAN transmission is blocked in observe mode")
        if self.mode is AccessMode.SIMULATED_WRITE and not simulated:
            raise SafetyViolation("simulated-write policy cannot authorize physical CAN")
        if self.mode is AccessMode.CONTROLLED_WRITE and (not self.vehicle_id or not self.change_ticket):
            raise SafetyViolation("controlled-write requires vehicle_id and change_ticket")
