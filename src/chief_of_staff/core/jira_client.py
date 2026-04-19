"""Jira REST API client — READ-ONLY. Uses POST /search/jql (v3), never modifies tickets."""

from __future__ import annotations

import requests
from requests.auth import HTTPBasicAuth


class JiraClient:
    SEARCH_ENDPOINT = "/rest/api/3/search/jql"

    def __init__(self, base_url: str, email: str, api_token: str):
        self.base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.auth = HTTPBasicAuth(email, api_token)
        self._session.headers.update({"Content-Type": "application/json"})

    def _search(self, body: dict) -> requests.Response:
        """All HTTP calls go through here — enforced read-only POST to search."""
        resp = self._session.post(
            f"{self.base_url}{self.SEARCH_ENDPOINT}", json=body
        )
        resp.raise_for_status()
        return resp

    def fetch_tickets(
        self,
        *,
        project: str | None = None,
        jql: str | None = None,
        filter_blockers: bool = False,
        max_results: int = 50,
    ) -> list[dict]:
        """Fetch Jira tickets. Provide either `project` or raw `jql`.

        Returns a flat list of dicts with keys: key, summary, status,
        assignee, priority, labels.

        Uses nextPageToken pagination (POST /search/jql does not accept startAt).
        """
        if jql is None:
            if project is None:
                raise ValueError("Must provide either project or jql")
            jql = f"project = {project} ORDER BY priority DESC"

        all_issues: list[dict] = []
        next_page_token: str | None = None

        while True:
            body: dict = {
                "jql": jql,
                "maxResults": max_results,
                "fields": ["summary", "status", "assignee", "priority", "labels"],
            }
            if next_page_token is not None:
                body["nextPageToken"] = next_page_token

            resp = self._search(body)
            data = resp.json()

            for issue in data.get("issues", []):
                all_issues.append(self._extract(issue))

            if data.get("isLast", True):
                break
            next_page_token = data.get("nextPageToken")
            if not next_page_token:
                break

        if filter_blockers:
            all_issues = [t for t in all_issues if t["status"] == "Blocked"]

        return all_issues

    @staticmethod
    def _extract(issue: dict) -> dict:
        fields = issue.get("fields", {})
        assignee = fields.get("assignee")
        priority = fields.get("priority")
        return {
            "key": issue["key"],
            "summary": fields.get("summary", ""),
            "status": (fields.get("status") or {}).get("name", ""),
            "assignee": assignee.get("displayName") if assignee else None,
            "priority": priority.get("name", "") if priority else "",
            "labels": fields.get("labels", []),
        }
