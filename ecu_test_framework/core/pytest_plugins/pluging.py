"""Pytest plugin entry points (filename retained as requested)."""


def pytest_configure(config) -> None:
    """Register framework markers without opening hardware connections."""
    config.addinivalue_line("markers", "ecu: test that exercises an ECU")
    config.addinivalue_line("markers", "bench(name): test requiring a named bench")
