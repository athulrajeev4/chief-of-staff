"""Tests for customer feedback feature."""

from __future__ import annotations

import pytest

from chief_of_staff.features.feedback.client import FeedbackClient


class FakeJira:
    def __init__(self, tickets: list[dict]):
        self._tickets = tickets
        self.last_jql: str | None = None

    def fetch_tickets(self, *, jql: str | None = None, **kw) -> list[dict]:
        self.last_jql = jql
        return self._tickets


ISSUE_TYPES = [
    {"name": "SUPPORT", "label": "Early Adopter Support", "signal_type": "support"},
    {"name": "FEEDBACK", "label": "Voice of Customer", "signal_type": "feedback"},
]

SAMPLE_TICKETS = [
    {"key": "PROJ-100", "summary": "Login broken", "status": "Open", "assignee": "Support", "priority": "High", "labels": ["SUPPORT"]},
    {"key": "PROJ-101", "summary": "Want dark mode", "status": "Open", "assignee": "Support", "priority": "Medium", "labels": ["FEEDBACK"]},
    {"key": "PROJ-102", "summary": "Onboarding confusing", "status": "Open", "assignee": "Support", "priority": "Medium", "labels": []},
]


class TestFeedbackClient:
    def test_fetch_constructs_jql(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = FeedbackClient(jira)
        client.fetch_feedback(ISSUE_TYPES, ["PROJ"], days=7)
        assert "SUPPORT" in jira.last_jql
        assert "FEEDBACK" in jira.last_jql
        assert "-7d" in jira.last_jql

    def test_fetch_custom_days(self):
        jira = FakeJira([])
        client = FeedbackClient(jira)
        client.fetch_feedback(ISSUE_TYPES, ["PROJ"], days=30)
        assert "-30d" in jira.last_jql

    def test_fetch_empty_types(self):
        jira = FakeJira([])
        client = FeedbackClient(jira)
        result = client.fetch_feedback([], ["PROJ"])
        assert result == []

    def test_fetch_empty_projects(self):
        jira = FakeJira([])
        client = FeedbackClient(jira)
        result = client.fetch_feedback(ISSUE_TYPES, [])
        assert result == []

    def test_tags_signal_type(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = FeedbackClient(jira)
        tagged = client.fetch_feedback(ISSUE_TYPES, ["PROJ"])
        support_ticket = next(t for t in tagged if t["key"] == "PROJ-100")
        assert support_ticket["signal_type"] == "support"

    def test_tags_voc_signal_type(self):
        jira = FakeJira(SAMPLE_TICKETS)
        client = FeedbackClient(jira)
        tagged = client.fetch_feedback(ISSUE_TYPES, ["PROJ"])
        voc = next(t for t in tagged if t["key"] == "PROJ-101")
        assert voc["signal_type"] == "feedback"


class TestGroupBySignalType:
    def test_groups_correctly(self):
        tickets = [
            {"key": "A", "signal_type": "support"},
            {"key": "B", "signal_type": "feedback"},
            {"key": "C", "signal_type": "support"},
        ]
        groups = FeedbackClient.group_by_signal_type(tickets)
        assert len(groups["support"]) == 2
        assert len(groups["feedback"]) == 1

    def test_empty_input(self):
        assert FeedbackClient.group_by_signal_type([]) == {}

    def test_defaults_to_support(self):
        tickets = [{"key": "X"}]
        groups = FeedbackClient.group_by_signal_type(tickets)
        assert "support" in groups
