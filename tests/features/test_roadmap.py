"""Tests for JPD roadmap feature."""

from __future__ import annotations

import pytest

from chief_of_staff.features.roadmap.client import RoadmapClient


class FakeJira:
    def __init__(self, tickets: list[dict]):
        self._tickets = tickets
        self.last_jql: str | None = None

    def fetch_tickets(self, *, jql: str | None = None, **kw) -> list[dict]:
        self.last_jql = jql
        return self._tickets


SAMPLE_IDEAS = [
    {"key": "JPD-1", "summary": "AI Assistant", "status": "In Progress", "assignee": "Alice", "priority": "High", "labels": []},
    {"key": "JPD-2", "summary": "Dark Mode", "status": "Backlog", "assignee": None, "priority": "Medium", "labels": []},
    {"key": "JPD-3", "summary": "API v2", "status": "Done", "assignee": "Bob", "priority": "High", "labels": []},
]


class TestRoadmapClient:
    def test_fetch_all_ideas(self):
        jira = FakeJira(SAMPLE_IDEAS)
        client = RoadmapClient(jira, project="JPD")
        ideas = client.fetch_ideas()
        assert len(ideas) == 3
        assert "project = JPD" in jira.last_jql

    def test_fetch_with_status_filter(self):
        jira = FakeJira(SAMPLE_IDEAS[:1])
        client = RoadmapClient(jira, project="JPD")
        ideas = client.fetch_ideas(status="In Progress")
        assert 'status = "In Progress"' in jira.last_jql

    def test_fetch_with_changed_since(self):
        jira = FakeJira([])
        client = RoadmapClient(jira, project="JPD")
        client.fetch_ideas(changed_since_days=7)
        assert "updated >= -7d" in jira.last_jql

    def test_enriches_with_idea_type(self):
        jira = FakeJira(SAMPLE_IDEAS[:1])
        client = RoadmapClient(jira, project="JPD", custom_fields={"impact": "cf_1"})
        ideas = client.fetch_ideas()
        assert ideas[0]["idea_type"] == "roadmap"
        assert "impact" in ideas[0]["scoring_fields"]


class TestRoadmapSummary:
    def test_summarize(self):
        jira = FakeJira(SAMPLE_IDEAS)
        client = RoadmapClient(jira, project="JPD")
        ideas = client.fetch_ideas()
        summary = client.summarize(ideas)

        assert summary["project"] == "JPD"
        assert summary["total_ideas"] == 3
        assert summary["by_status"]["In Progress"] == 1
        assert summary["by_status"]["Backlog"] == 1
        assert summary["by_status"]["Done"] == 1

    def test_summarize_empty(self):
        client = RoadmapClient(FakeJira([]), project="JPD")
        summary = client.summarize([])
        assert summary["total_ideas"] == 0
        assert summary["by_status"] == {}
