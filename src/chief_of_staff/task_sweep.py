"""Scan follow-up markdown files for overdue tasks, upcoming deadlines, and patterns."""

from __future__ import annotations

import datetime
import re
from collections import Counter

_ITEM_RE = re.compile(
    r"^- \[([ xX])\]\s+(.+?):\s+(.+?)\s*—\s*due:\s*(\d{4}-\d{2}-\d{2})",
    re.MULTILINE,
)


def parse_follow_ups(text: str) -> list[dict]:
    """Parse markdown follow-up items into structured dicts."""
    items: list[dict] = []
    for match in _ITEM_RE.finditer(text):
        checkbox, owner, task, due_str = match.groups()
        items.append({
            "owner": owner.strip(),
            "task": task.strip(),
            "due": datetime.date.fromisoformat(due_str),
            "done": checkbox.lower() == "x",
        })
    return items


def find_overdue(
    items: list[dict],
    *,
    today: datetime.date | None = None,
) -> list[dict]:
    """Return incomplete items past their due date."""
    today = today or datetime.date.today()
    return [i for i in items if not i["done"] and i["due"] < today]


def find_due_within(
    items: list[dict],
    *,
    days: int,
    today: datetime.date | None = None,
) -> list[dict]:
    """Return incomplete items due within the next `days` days (inclusive)."""
    today = today or datetime.date.today()
    horizon = today + datetime.timedelta(days=days)
    return [
        i for i in items
        if not i["done"] and today <= i["due"] <= horizon
    ]


def detect_patterns(overdue_items: list[dict]) -> list[dict]:
    """Flag owners with 2+ overdue items as repeat offenders."""
    counts = Counter(i["owner"] for i in overdue_items)
    return [
        {"owner": owner, "count": count}
        for owner, count in counts.items()
        if count >= 2
    ]
