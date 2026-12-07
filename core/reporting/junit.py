"""JUnit XML reporting helpers (pytest can produce the XML report directly)."""


def pytest_args(output_path: str = "artifacts/junit.xml") -> list[str]:
    return ["--junitxml", output_path]
