"""Roadmap client — queries Jira Product Discovery ideas via Jira REST API.

JPD ideas are stored as Jira issues in a dedicated project. We query them
through the standard search endpoint with custom fields for impact/effort/confidence.
"""

from __future__ import annotations

from typing import Any

from chief_of_staff.core.jira_client import JiraClient


class RoadmapClient:
    """Reads JPD ideas from Jira."""

    def __init__(
        self,
        jira: JiraClient,
        project: str,
        custom_fields: dict[str, str] | None = None,
    ):
        self._jira = jira
        self._project = project
        self._fields = custom_fields or {}

    def fetch_ideas(
        self,
        *,
        status: str | None = None,
        changed_since_days: int | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch roadmap ideas from JPD.

        If *status* is given, filter by idea status.
        If *changed_since_days* is given, only return recently updated ideas.
        """
        clauses = [f"project = {self._project}"]

        if status:
            clauses.append(f'status = "{status}"')
        if changed_since_days:
            clauses.append(f"updated >= -{changed_since_days}d")

        jql = " AND ".join(clauses) + " ORDER BY updated DESC"
        raw = self._jira.fetch_tickets(jql=jql)
        return [self._enrich(t) for t in raw]

    def _enrich(self, ticket: dict) -> dict:
        """Tag ticket as a roadmap idea with scoring fields noted."""
        return {
            **ticket,
            "idea_type": "roadmap",
            "scoring_fields": list(self._fields.keys()),
        }

    def summarize(self, ideas: list[dict]) -> dict[str, Any]:
        """Build a roadmap summary."""
        by_status: dict[str, int] = {}
        for idea in ideas:
            s = idea.get("status", "Unknown")
            by_status[s] = by_status.get(s, 0) + 1

        return {
            "project": self._project,
            "total_ideas": len(ideas),
            "by_status": by_status,
            "ideas": ideas,
        }
