"""Competitive monitor — structures competitor config for agent consumption.

The actual monitoring (browser-based page scanning, diffing) is done by the
OpenClaw agent via the competitive-intel skill. This module handles the
data model and config interface for the CLI.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from chief_of_staff.config import CompetitorConfig


class CompetitiveMonitor:
    """Structures competitor data for scanning."""

    def __init__(self, competitors: list[CompetitorConfig]):
        self._competitors = competitors

    @staticmethod
    def validate_url(url: str) -> bool:
        """Check if a URL is well-formed with scheme and netloc."""
        try:
            parsed = urlparse(url)
            return bool(parsed.scheme in ("http", "https") and parsed.netloc)
        except Exception:
            return False

    def validate_all_urls(self) -> list[dict[str, str]]:
        """Return a list of invalid URLs across all competitors."""
        invalid: list[dict[str, str]] = []
        for c in self._competitors:
            for url_type, url in c.urls.items():
                if not self.validate_url(url):
                    invalid.append({
                        "competitor": c.name,
                        "type": url_type,
                        "url": url,
                        "error": "Invalid URL format",
                    })
        return invalid

    def list_competitors(self) -> list[dict[str, Any]]:
        """Return all configured competitors as dicts."""
        return [
            {
                "name": c.name,
                "segments": c.segments,
                "urls": c.urls,
            }
            for c in self._competitors
        ]

    def get_competitor(self, name: str) -> dict[str, Any] | None:
        """Get a specific competitor by name (case-insensitive)."""
        for c in self._competitors:
            if c.name.lower() == name.lower():
                return {
                    "name": c.name,
                    "segments": c.segments,
                    "urls": c.urls,
                }
        return None

    def get_scan_targets(self, name: str | None = None) -> list[dict[str, Any]]:
        """Get URL scan targets for one or all competitors.

        Returns a flat list of {competitor, url_type, url} dicts, suitable
        for the agent to iterate over with the browser tool.
        """
        targets: list[dict[str, Any]] = []
        competitors = self._competitors
        if name:
            competitors = [c for c in competitors if c.name.lower() == name.lower()]

        for c in competitors:
            for url_type, url in c.urls.items():
                targets.append({
                    "competitor": c.name,
                    "type": url_type,
                    "url": url,
                    "segments": c.segments,
                })

        return targets

    def scan_summary(self, name: str | None = None) -> dict[str, Any]:
        """Produce a scan config summary for the agent."""
        targets = self.get_scan_targets(name)
        return {
            "total_targets": len(targets),
            "competitors": list({t["competitor"] for t in targets}),
            "targets": targets,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
