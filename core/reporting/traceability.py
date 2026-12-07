"""Helpers for linking test cases to requirements and ECU variants."""


def requirement_id(item) -> str | None:
    """Read an optional ``requirement`` pytest marker from a test item."""
    marker = item.get_closest_marker("requirement")
    if marker is None or not marker.args:
        return None
    return str(marker.args[0])
