"""Lightweight ECU configuration schema checks using only the standard library."""

from __future__ import annotations

from collections.abc import Mapping

REQUIRED_FIELDS = frozenset({"name", "doip_host", "logical_address", "tester_address"})


def validate_ecu_config(config: Mapping[str, object]) -> None:
    """Raise ``ValueError`` when required ECU settings are absent or invalid."""
    missing = REQUIRED_FIELDS.difference(config)
    if missing:
        raise ValueError(f"missing ECU configuration fields: {', '.join(sorted(missing))}")
    if not isinstance(config["name"], str) or not config["name"].strip():
        raise ValueError("name must be a non-empty string")
    if not isinstance(config["doip_host"], str) or not config["doip_host"].strip():
        raise ValueError("doip_host must be a non-empty hostname or IP address")
    for field in ("logical_address", "tester_address"):
        value = config[field]
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 0xFFFF:
            raise ValueError(f"{field} must be a 16-bit logical address")
