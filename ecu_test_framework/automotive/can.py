"""Validated CAN and CAN FD values, independent of any vendor adapter."""

from dataclasses import dataclass


class CanFrameError(ValueError):
    """Raised when a CAN frame violates its wire-level constraints."""


@dataclass(frozen=True, slots=True)
class CanFrame:
    arbitration_id: int
    data: bytes
    is_extended_id: bool = False
    is_fd: bool = False
    bitrate_switch: bool = False

    def __post_init__(self) -> None:
        max_id = 0x1FFFFFFF if self.is_extended_id else 0x7FF
        if not 0 <= self.arbitration_id <= max_id:
            raise CanFrameError(f"arbitration ID must be in [0, 0x{max_id:X}]")
        if not isinstance(self.data, bytes):
            raise CanFrameError("data must be bytes")
        limit = 64 if self.is_fd else 8
        if len(self.data) > limit:
            raise CanFrameError(f"{('CAN FD' if self.is_fd else 'CAN')} payload exceeds {limit} bytes")
        if self.bitrate_switch and not self.is_fd:
            raise CanFrameError("bitrate switching is only valid for CAN FD")

    @classmethod
    def from_hex(cls, arbitration_id: int, payload: str, **flags: bool) -> "CanFrame":
        """Build a frame from whitespace-separated hexadecimal bytes."""
        try:
            data = bytes.fromhex(payload)
        except ValueError as exc:
            raise CanFrameError(f"invalid hexadecimal payload: {exc}") from exc
        return cls(arbitration_id=arbitration_id, data=data, **flags)
