"""Example ECU endpoint settings; avoid committing production credentials."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EcuConfig:
    name: str
    doip_host: str
    logical_address: int
    tester_address: int = 0x0E00
    doip_port: int = 13400
    timeout_s: float = 5.0

    def __post_init__(self) -> None:
        if not self.name.strip() or not self.doip_host.strip():
            raise ValueError("name and doip_host must not be blank")
        for field_name in ("logical_address", "tester_address"):
            address = getattr(self, field_name)
            if isinstance(address, bool) or not 0 <= address <= 0xFFFF:
                raise ValueError(f"{field_name} must be a 16-bit logical address")
        if not 1 <= self.doip_port <= 65535:
            raise ValueError("doip_port must be in [1, 65535]")
        if self.timeout_s <= 0:
            raise ValueError("timeout_s must be positive")


ECU = EcuConfig(name="example-ecu", doip_host="127.0.0.1", logical_address=0x0E80)
