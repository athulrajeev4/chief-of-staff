"""Sprint client — wraps core JiraClient with sprint-specific queries."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import requests

from chief_of_staff.core.jira_client import JiraClient


class SprintClient:
    """Reads sprint data from Jira for configured teams."""

    def __init__(self, jira: JiraClient, team_field: str, blocker_statuses: list[str] | None = None):
        self._jira = jira
        self._team_field = team_field
        self._blocker_statuses = blocker_statuses or ["Blocked"]

    def fetch_sprint_meta(self, board_id: int) -> dict[str, Any] | None:
        """Fetch active sprint metadata from the Jira Agile API.

        Returns sprint name, start/end dates, and days remaining.
        Returns None if no active sprint is found.
        """
        url = f"{self._jira.base_url}/rest/agile/1.0/board/{board_id}/sprint"
        resp = self._jira._session.get(url, params={"state": "active"})
        resp.raise_for_status()
        data = resp.json()
        sprints = data.get("values", [])
        if not sprints:
            return None

        sprint = sprints[0]
        start = sprint.get("startDate", "")
        end = sprint.get("endDate", "")
        days_remaining = None
        if end:
            try:
                end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
                days_remaining = max(0, (end_dt - datetime.now(timezone.utc)).days)
            except ValueError:
                pass

        return {
            "id": sprint.get("id"),
            "name": sprint.get("name", ""),
            "state": sprint.get("state", ""),
            "startDate": start,
            "endDate": end,
            "days_remaining": days_remaining,
        }

    def fetch_sprint_status(
        self,
        teams: list[str],
        *,
        team: str | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch current sprint tickets for the given teams.

        If *team* is given, only that team is queried. Otherwise all *teams*.
        Returns a list of structured ticket dicts with sprint metadata.
        """
        target_teams = [team] if team else teams
        if not target_teams:
            return []

        team_list = ", ".join(f'"{t}"' for t in target_teams)
        jql = (
            f'"{self._team_field}" in ({team_list}) '
            f"AND sprint in openSprints() ORDER BY priority DESC"
        )

        raw_tickets = self._jira.fetch_tickets(jql=jql)
        return [self._enrich(t) for t in raw_tickets]

    def _enrich(self, ticket: dict) -> dict:
        """Add sprint-specific analysis to a ticket."""
        status = ticket.get("status", "")
        is_blocked = status in self._blocker_statuses
        is_at_risk = status in ("To Do", "Open") or is_blocked
        return {
            **ticket,
            "is_blocked": is_blocked,
            "is_at_risk": is_at_risk,
        }

    def summarize(self, tickets: list[dict], teams: list[str]) -> dict[str, Any]:
        """Build a per-team summary from enriched tickets."""
        by_team: dict[str, list[dict]] = {t: [] for t in teams}
        unassigned: list[dict] = []

        for t in tickets:
            placed = False
            for team in teams:
                if team.lower() in (t.get("labels") or []) or not placed:
                    by_team.setdefault(team, []).append(t)
                    placed = True
                    break
            if not placed:
                unassigned.append(t)

        summaries: dict[str, Any] = {}
        for team_name, team_tickets in by_team.items():
            total = len(team_tickets)
            done = sum(1 for t in team_tickets if t["status"] in ("Done", "Closed", "Resolved"))
            in_progress = sum(1 for t in team_tickets if t["status"] == "In Progress")
            at_risk = sum(1 for t in team_tickets if t.get("is_at_risk"))
            blocked = sum(1 for t in team_tickets if t.get("is_blocked"))

            summaries[team_name] = {
                "total": total,
                "done": done,
                "in_progress": in_progress,
                "to_do": total - done - in_progress,
                "at_risk": at_risk,
                "blocked": blocked,
                "completion_pct": round(done / total * 100, 1) if total else 0,
                "at_risk_items": [t for t in team_tickets if t.get("is_at_risk")],
                "blocked_items": [t for t in team_tickets if t.get("is_blocked")],
            }

        return {
            "teams": summaries,
            "total_tickets": len(tickets),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
