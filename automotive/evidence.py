"""Append-only, hash-linked JSONL evidence for test actions and results."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class EvidenceRecorder:
    def __init__(self, path: str | Path, run_id: str) -> None:
        if not run_id.strip():
            raise ValueError("run_id must not be blank")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id
        self._previous_hash = "0" * 64
        if self.path.exists() and self.path.stat().st_size:
            raise FileExistsError(f"evidence file already exists: {self.path}")

    def record(self, event: str, details: dict[str, Any]) -> str:
        if not event.strip():
            raise ValueError("event must not be blank")
        body = {
            "run_id": self.run_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "details": details,
            "previous_hash": self._previous_hash,
        }
        canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        row = dict(body, hash=digest)
        with self.path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
        self._previous_hash = digest
        return digest
