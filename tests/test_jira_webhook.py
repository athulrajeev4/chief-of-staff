import json

from chief_of_staff.jira_webhook import parse_webhook


class TestParseWebhook:
    def test_parses_blocked_event(self, sample_jira_webhook_payload):
        result = parse_webhook(sample_jira_webhook_payload)

        assert result["key"] == "PROJ-102"
        assert result["summary"] == "Frontend integration with auth API"
        assert result["event"] == "jira:issue_updated"
        assert result["assignee"] == "Amit"

    def test_extracts_status_change(self, sample_jira_webhook_payload):
        result = parse_webhook(sample_jira_webhook_payload)

        assert len(result["changes"]) == 1
        change = result["changes"][0]
        assert change["field"] == "status"
        assert change["from"] == "In Progress"
        assert change["to"] == "Blocked"

    def test_detects_blocker(self, sample_jira_webhook_payload):
        result = parse_webhook(sample_jira_webhook_payload)
        assert result["is_blocker"] is True

    def test_non_blocker_event(self):
        payload = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "key": "PROJ-103",
                "fields": {
                    "summary": "Update docs",
                    "status": {"name": "In Review"},
                    "assignee": {"displayName": "Priya"},
                    "priority": {"name": "Low"},
                },
            },
            "changelog": {
                "items": [
                    {
                        "field": "priority",
                        "fromString": "Medium",
                        "toString": "Low",
                    }
                ]
            },
        }
        result = parse_webhook(payload)
        assert result["is_blocker"] is False
        assert result["changes"][0]["field"] == "priority"

    def test_formats_alert_message(self, sample_jira_webhook_payload):
        result = parse_webhook(sample_jira_webhook_payload)
        assert "alert" in result
        assert "PROJ-102" in result["alert"]
        assert "Blocked" in result["alert"]

    def test_handles_malformed_payload(self):
        result = parse_webhook({})
        assert result["key"] is None
        assert result["changes"] == []

    def test_handles_missing_assignee(self):
        payload = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "key": "PROJ-999",
                "fields": {
                    "summary": "Unassigned ticket",
                    "status": {"name": "Open"},
                    "assignee": None,
                    "priority": {"name": "Medium"},
                },
            },
            "changelog": {"items": []},
        }
        result = parse_webhook(payload)
        assert result["assignee"] is None
