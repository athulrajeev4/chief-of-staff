"""Tests for sprint tracking feature."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest
import responses

from chief_of_staff.features.sprint.client import SprintClient


class FakeJira:
    """Minimal JiraClient stub for testing."""

    def __init__(self, tickets: list[dict], base_url: str = "https://test.atlassian.net"):
        self._tickets = tickets
        self.last_jql: str | None = None
        self.base_url = base_url
        self._session = MagicMock()

    def fetch_tickets(self, *, jql: str | None = None, **kw) -> list[dict]:
        self.last_jql = jql
        return self._tickets


SAMPLE_TICKETS = [
    {"key": "PROJ-1", "summary": "Build AI widget", "status": "In Progress", "assignee": "Alice", "priority": "High", "labels": []},
    {"key": "PROJ-2", "summary": "Fix login bug", "status": "Done", "assignee": "Bob", "priority": "Medium", "labels": []},
    {"key": "PROJ-3", "summary": "Design landing page", "status": "To Do", "assignee": "Carol", "priority": "Low", "labels": []},
    {"key": "PROJ-4", "summary": "API Gateway", "status": "Blocked", "assignee": "Dave", "priority": "High", "labels": []},
]


class TestSprintClient:
    def test_fetch_constructs_jql(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = SprintClient(jira, team_field="customfield_10100")
        client.fetch_sprint_status(["AI Employee", "XBert"])
        assert '"AI Employee"' in jira.last_jql
        assert '"XBert"' in jira.last_jql
        assert "openSprints()" in jira.last_jql

    def test_fetch_single_team(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = SprintClient(jira, team_field="customfield_10100")
        client.fetch_sprint_status(["AI Employee", "XBert"], team="AI Employee")
        assert '"AI Employee"' in jira.last_jql
        assert '"XBert"' not in jira.last_jql

    def test_fetch_empty_teams(self):
        jira = FakeJira([])
        client = SprintClient(jira, team_field="cf")
        result = client.fetch_sprint_status([])
        assert result == []

    def test_enriches_at_risk(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = SprintClient(jira, team_field="cf", blocker_statuses=["Blocked"])
        tickets = client.fetch_sprint_status(["Team"])
        to_do = next(t for t in tickets if t["key"] == "PROJ-3")
        assert to_do["is_at_risk"] is True
        assert to_do["is_blocked"] is False

    def test_enriches_blocked(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = SprintClient(jira, team_field="cf", blocker_statuses=["Blocked"])
        tickets = client.fetch_sprint_status(["Team"])
        blocked = next(t for t in tickets if t["key"] == "PROJ-4")
        assert blocked["is_blocked"] is True
        assert blocked["is_at_risk"] is True

    def test_enriches_done_not_at_risk(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = SprintClient(jira, team_field="cf")
        tickets = client.fetch_sprint_status(["Team"])
        done = next(t for t in tickets if t["key"] == "PROJ-2")
        assert done["is_at_risk"] is False
        assert done["is_blocked"] is False


class TestSprintSummary:
    def test_summarize_counts(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = SprintClient(jira, team_field="cf", blocker_statuses=["Blocked"])
        tickets = client.fetch_sprint_status(["Core"])
        summary = client.summarize(tickets, ["Core"])

        core = summary["teams"]["Core"]
        assert core["total"] == 4
        assert core["done"] == 1
        assert core["in_progress"] == 1
        assert core["blocked"] == 1
        assert core["at_risk"] >= 1

    def test_summarize_completion_pct(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = SprintClient(jira, team_field="cf")
        tickets = client.fetch_sprint_status(["Team"])
        summary = client.summarize(tickets, ["Team"])
        assert summary["teams"]["Team"]["completion_pct"] == 25.0

    def test_summarize_empty(self):
        jira = FakeJira([])
        client = SprintClient(jira, team_field="cf")
        summary = client.summarize([], ["Team"])
        assert summary["teams"]["Team"]["total"] == 0
        assert summary["teams"]["Team"]["completion_pct"] == 0

    def test_summarize_has_timestamp(self):
        jira = FakeJira([])
        client = SprintClient(jira, team_field="cf")
        summary = client.summarize([], ["T"])
        assert "timestamp" in summary


class TestFetchSprintMeta:
    def test_fetch_sprint_meta_returns_sprint(self):
        jira = FakeJira([])
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "values": [{
                "id": 42,
                "name": "Sprint 10",
                "state": "active",
                "startDate": "2026-04-14T00:00:00.000Z",
                "endDate": "2026-04-28T00:00:00.000Z",
            }]
        }
        mock_resp.raise_for_status = MagicMock()
        jira._session.get.return_value = mock_resp

        client = SprintClient(jira, team_field="cf")
        meta = client.fetch_sprint_meta(board_id=5)
        assert meta is not None
        assert meta["name"] == "Sprint 10"
        assert meta["id"] == 42
        assert isinstance(meta["days_remaining"], int)

    def test_fetch_sprint_meta_no_active(self):
        jira = FakeJira([])
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"values": []}
        mock_resp.raise_for_status = MagicMock()
        jira._session.get.return_value = mock_resp

        client = SprintClient(jira, team_field="cf")
        assert client.fetch_sprint_meta(board_id=5) is None
