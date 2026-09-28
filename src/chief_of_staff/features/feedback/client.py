"""Feedback client — fetches support/FEEDBACK tickets from Jira and tags them."""

from __future__ import annotations

from typing import Any

from chief_of_staff.core.jira_client import JiraClient


class FeedbackClient:
    """Reads customer feedback tickets from Jira."""

    def __init__(self, jira: JiraClient):
        self._jira = jira

    def fetch_feedback(
        self,
        issue_types: list[dict[str, str]],
        projects: list[str],
        *,
        days: int = 7,
    ) -> list[dict[str, Any]]:
        """Fetch feedback tickets of the given issue types from the last *days*.

        Each ticket is tagged with ``signal_type`` from the matching issue type config.
        """
        if not issue_types or not projects:
            return []

        type_names = [it["name"] for it in issue_types if "name" in it]
        type_map = {it["name"]: it.get("signal_type", "support") for it in issue_types}
        project_list = ", ".join(projects)
        type_list = ", ".join(f'"{t}"' for t in type_names)

        jql = (
            f"project in ({project_list}) "
            f"AND issuetype in ({type_list}) "
            f"AND created >= -{days}d "
            f"ORDER BY created DESC"
        )

        raw_tickets = self._jira.fetch_tickets(jql=jql)
        return [self._tag(t, type_map) for t in raw_tickets]

    @staticmethod
    def _tag(ticket: dict, type_map: dict[str, str]) -> dict:
        """Add signal_type based on labels or default to 'support'."""
        signal_type = "support"
        for label in ticket.get("labels", []):
            if label in type_map:
                signal_type = type_map[label]
                break
        return {**ticket, "signal_type": signal_type}

    @staticmethod
    def group_by_signal_type(tickets: list[dict]) -> dict[str, list[dict]]:
        """Group tickets by signal_type."""
        groups: dict[str, list[dict]] = {}
        for t in tickets:
            st = t.get("signal_type", "support")
            groups.setdefault(st, []).append(t)
        return groups
