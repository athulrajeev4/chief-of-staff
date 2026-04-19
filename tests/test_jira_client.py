import json

import responses

from chief_of_staff.jira_client import JiraClient

BASE_URL = "https://test.atlassian.net"
SEARCH_URL = f"{BASE_URL}/rest/api/3/search/jql"
EMAIL = "pm@test.com"
TOKEN = "test-token"

SAMPLE_ISSUES = {
    "issues": [
        {
            "key": "PROJ-101",
            "fields": {
                "summary": "Implement auth API",
                "status": {"name": "In Progress"},
                "assignee": {"displayName": "Rahul"},
                "priority": {"name": "High"},
                "labels": ["backend"],
            },
        },
        {
            "key": "PROJ-102",
            "fields": {
                "summary": "Frontend auth integration",
                "status": {"name": "Blocked"},
                "assignee": {"displayName": "Amit"},
                "priority": {"name": "High"},
                "labels": ["frontend"],
            },
        },
    ],
    "isLast": True,
    "nextPageToken": None,
}


def _make_client():
    return JiraClient(base_url=BASE_URL, email=EMAIL, api_token=TOKEN)


class TestJiraClient:
    @responses.activate
    def test_fetches_tickets_by_project(self):
        responses.add(responses.POST, SEARCH_URL, json=SAMPLE_ISSUES, status=200)
        client = _make_client()
        tickets = client.fetch_tickets(project="PROJ")

        assert len(tickets) == 2
        assert tickets[0]["key"] == "PROJ-101"
        assert tickets[1]["key"] == "PROJ-102"

    @responses.activate
    def test_extracts_structured_fields(self):
        responses.add(responses.POST, SEARCH_URL, json=SAMPLE_ISSUES, status=200)
        client = _make_client()
        tickets = client.fetch_tickets(project="PROJ")

        t = tickets[0]
        assert t["key"] == "PROJ-101"
        assert t["summary"] == "Implement auth API"
        assert t["status"] == "In Progress"
        assert t["assignee"] == "Rahul"
        assert t["priority"] == "High"

    @responses.activate
    def test_filter_blockers(self):
        responses.add(responses.POST, SEARCH_URL, json=SAMPLE_ISSUES, status=200)
        client = _make_client()
        tickets = client.fetch_tickets(project="PROJ", filter_blockers=True)

        assert len(tickets) == 1
        assert tickets[0]["key"] == "PROJ-102"
        assert tickets[0]["status"] == "Blocked"

    @responses.activate
    def test_handles_empty_results(self):
        responses.add(
            responses.POST, SEARCH_URL,
            json={"issues": [], "isLast": True, "nextPageToken": None},
            status=200,
        )
        client = _make_client()
        tickets = client.fetch_tickets(project="PROJ")
        assert tickets == []

    @responses.activate
    def test_handles_unassigned_tickets(self):
        issue_data = {
            "issues": [
                {
                    "key": "PROJ-105",
                    "fields": {
                        "summary": "Fix auth tests",
                        "status": {"name": "To Do"},
                        "assignee": None,
                        "priority": {"name": "High"},
                        "labels": ["bug"],
                    },
                }
            ],
            "isLast": True,
            "nextPageToken": None,
        }
        responses.add(responses.POST, SEARCH_URL, json=issue_data, status=200)
        client = _make_client()
        tickets = client.fetch_tickets(project="PROJ")

        assert tickets[0]["assignee"] is None

    @responses.activate
    def test_handles_pagination(self):
        page1 = {
            "issues": [SAMPLE_ISSUES["issues"][0]],
            "isLast": False,
            "nextPageToken": "abc123token",
        }
        page2 = {
            "issues": [SAMPLE_ISSUES["issues"][1]],
            "isLast": True,
            "nextPageToken": None,
        }
        responses.add(responses.POST, SEARCH_URL, json=page1, status=200)
        responses.add(responses.POST, SEARCH_URL, json=page2, status=200)

        client = _make_client()
        tickets = client.fetch_tickets(project="PROJ", max_results=1)

        assert len(tickets) == 2
        body2 = json.loads(responses.calls[1].request.body)
        assert body2["nextPageToken"] == "abc123token"

    @responses.activate
    def test_auth_error_raises(self):
        responses.add(
            responses.POST, SEARCH_URL,
            json={"errorMessages": ["Unauthorized"]},
            status=401,
        )
        client = _make_client()
        try:
            client.fetch_tickets(project="PROJ")
            assert False, "Should have raised"
        except Exception as e:
            assert "401" in str(e) or "Unauthorized" in str(e).lower()

    @responses.activate
    def test_custom_jql(self):
        responses.add(responses.POST, SEARCH_URL, json=SAMPLE_ISSUES, status=200)
        client = _make_client()
        client.fetch_tickets(jql="project = PROJ AND sprint in openSprints()")

        body = json.loads(responses.calls[0].request.body)
        assert "jql" in body
        assert "openSprints" in body["jql"]

    @responses.activate
    def test_no_startAt_in_request(self):
        responses.add(responses.POST, SEARCH_URL, json=SAMPLE_ISSUES, status=200)
        client = _make_client()
        client.fetch_tickets(project="PROJ")

        body = json.loads(responses.calls[0].request.body)
        assert "startAt" not in body
