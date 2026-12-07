"""Small UDS response helpers (ISO 14229 service identifiers)."""

from dataclasses import dataclass


class UdsResponseError(ValueError):
    """Malformed or unexpected UDS response."""


@dataclass(frozen=True, slots=True)
class UdsNegativeResponse:
    rejected_service: int
    nrc: int


@dataclass(frozen=True, slots=True)
class UdsResponse:
    service_id: int
    payload: bytes
    negative: UdsNegativeResponse | None = None

    @classmethod
    def parse(cls, raw: bytes) -> "UdsResponse":
        if not raw:
            raise UdsResponseError("empty UDS response")
        if raw[0] == 0x7F:
            if len(raw) != 3:
                raise UdsResponseError("negative response must contain 0x7F, rejected SID, and NRC")
            return cls(
                service_id=raw[1],
                payload=b"",
                negative=UdsNegativeResponse(rejected_service=raw[1], nrc=raw[2]),
            )
        return cls(service_id=raw[0], payload=raw[1:])

    def require_positive_for(self, requested_service: int) -> bytes:
        if not 0 <= requested_service <= 0xBF:
            raise UdsResponseError("requested service ID must be in [0, 0xBF]")
        if self.negative:
            raise UdsResponseError(
                f"service 0x{self.negative.rejected_service:02X} rejected with NRC 0x{self.negative.nrc:02X}"
            )
        expected = requested_service + 0x40
        if self.service_id != expected:
            raise UdsResponseError(
                f"expected positive SID 0x{expected:02X}, received 0x{self.service_id:02X}"
            )
        return self.payload
