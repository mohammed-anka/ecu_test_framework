"""HTML report configuration helpers."""


def pytest_args(output_path: str = "artifacts/report.html") -> list[str]:
    """Return pytest-html options; install that plugin in the build environment."""
    return ["--html", output_path, "--self-contained-html"]
