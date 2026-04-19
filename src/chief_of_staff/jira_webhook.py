"""Parse Jira webhook POST payloads into concise structured alerts."""

from __future__ import annotations


def parse_webhook(payload: dict) -> dict:
    """Extract key fields from a Jira webhook payload and produce an alert."""
    issue = payload.get("issue") or {}
    fields = issue.get("fields") or {}
    changelog = payload.get("changelog") or {}

    assignee_obj = fields.get("assignee")
    assignee = assignee_obj.get("displayName") if assignee_obj else None
    status = (fields.get("status") or {}).get("name", "")
    key = issue.get("key")
    summary = fields.get("summary", "")

    changes = []
    for item in changelog.get("items", []):
        changes.append({
            "field": item.get("field", ""),
            "from": item.get("fromString", ""),
            "to": item.get("toString", ""),
        })

    is_blocker = any(
        c["field"] == "status" and c["to"] == "Blocked" for c in changes
    )

    alert = _format_alert(key, summary, assignee, status, changes, is_blocker)

    return {
        "key": key,
        "summary": summary,
        "event": payload.get("webhookEvent", ""),
        "assignee": assignee,
        "status": status,
        "priority": (fields.get("priority") or {}).get("name", ""),
        "changes": changes,
        "is_blocker": is_blocker,
        "alert": alert,
    }


def _format_alert(
    key: str | None,
    summary: str,
    assignee: str | None,
    status: str,
    changes: list[dict],
    is_blocker: bool,
) -> str:
    if not key:
        return ""

    parts = [f"[{key}] {summary}"]
    if assignee:
        parts.append(f"Assignee: {assignee}")
    parts.append(f"Status: {status}")

    for c in changes:
        parts.append(f"  {c['field']}: {c['from']} → {c['to']}")

    if is_blocker:
        parts.insert(0, "🚨 BLOCKER ALERT")

    return "\n".join(parts)
