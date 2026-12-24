"""Saved results: one JSON file per unit of work, so long runs can resume."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ciphercut.config import environment


class MissingResultError(FileNotFoundError):
    """A command needs a result that has not been produced yet."""


class ResultStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def path(self, name: str) -> Path:
        return self.root / f"{name}.json"

    def has(self, name: str, config: dict[str, Any]) -> bool:
        """True when a result exists and was made with the same settings."""
        path = self.path(name)
        if not path.exists():
            return False
        saved = json.loads(path.read_text(encoding="utf-8")).get("config")
        return bool(saved == json.loads(json.dumps(config)))

    def save(self, name: str, config: dict[str, Any], data: dict[str, Any]) -> Path:
        """Write atomically, so an interrupted run never leaves half a file."""
        path = self.path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "name": name,
            "created": datetime.now(UTC).isoformat(timespec="seconds"),
            "config": config,
            "environment": environment(),
            "data": data,
        }
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        os.replace(temporary, path)
        return path

    def record(self, name: str) -> dict[str, Any]:
        path = self.path(name)
        if not path.exists():
            raise MissingResultError(f"no saved result '{name}' in {self.root}")
        loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return loaded

    def load(self, name: str) -> dict[str, Any]:
        data: dict[str, Any] = self.record(name)["data"]
        return data
