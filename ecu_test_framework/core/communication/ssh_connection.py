"""SSH command adapter using the system OpenSSH client."""

from __future__ import annotations

import subprocess


class SshConnection:
    def __init__(self, host: str, user: str, timeout_s: float = 10.0) -> None:
        if not host.strip() or not user.strip():
            raise ValueError("host and user must not be blank")
        if timeout_s <= 0:
            raise ValueError("timeout_s must be positive")
        self.host = host
        self.user = user
        self.timeout_s = timeout_s

    def run(self, command: str) -> subprocess.CompletedProcess[str]:
        """Run a command through OpenSSH; authentication is delegated to ssh."""
        if not command.strip():
            raise ValueError("command must not be blank")
        return subprocess.run(
            ["ssh", "-o", "BatchMode=yes", f"{self.user}@{self.host}", command],
            check=False,
            capture_output=True,
            text=True,
            timeout=self.timeout_s,
        )
