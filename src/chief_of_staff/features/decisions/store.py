"""Decision store — manages the flat-file decision log in memory/decisions/."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class DecisionStore:
    """Read/append decision records stored as line-delimited JSON."""

    def __init__(self, memory_dir: Path):
        self._dir = memory_dir / "decisions"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._log_file = self._dir / "log.jsonl"

    def append(self, decision: dict[str, Any]) -> dict[str, Any]:
        """Append a decision record to the log. Returns the normalized record."""
        record = {
            "timestamp": decision.get("timestamp", datetime.now(timezone.utc).isoformat()),
            "what": decision.get("what", ""),
            "who": decision.get("who", ""),
            "context": decision.get("context", ""),
            "alternatives": decision.get("alternatives", []),
            "source": decision.get("source", ""),
        }
        with self._log_file.open("a") as f:
            f.write(json.dumps(record) + "\n")
        return record

    def list_decisions(self, *, days: int | None = None) -> list[dict[str, Any]]:
        """Read decisions from the log, optionally filtering by recency."""
        if not self._log_file.exists():
            return []

        decisions = []
        for line in self._log_file.read_text().strip().splitlines():
            if not line.strip():
                continue
            try:
                decisions.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        if days is not None:
            now = datetime.now(timezone.utc)
            filtered = []
            for d in decisions:
                try:
                    ts = datetime.fromisoformat(d["timestamp"])
                    if (now - ts).days <= days:
                        filtered.append(d)
                except (KeyError, ValueError):
                    filtered.append(d)
            decisions = filtered

        return decisions

    def search(self, keyword: str, *, days: int | None = None) -> list[dict[str, Any]]:
        """Search decisions by keyword across what, who, context, and source fields."""
        decisions = self.list_decisions(days=days)
        keyword_lower = keyword.lower()
        return [
            d for d in decisions
            if keyword_lower in d.get("what", "").lower()
            or keyword_lower in d.get("who", "").lower()
            or keyword_lower in d.get("context", "").lower()
            or keyword_lower in d.get("source", "").lower()
            or any(keyword_lower in alt.lower() for alt in d.get("alternatives", []))
        ]

    def count(self) -> int:
        """Count total decisions in the log."""
        if not self._log_file.exists():
            return 0
        return sum(1 for line in self._log_file.read_text().strip().splitlines() if line.strip())
