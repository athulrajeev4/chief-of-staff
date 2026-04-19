import json
from datetime import datetime, timezone

import responses

from chief_of_staff.granola_client import GranolaClient

BASE_URL = "https://public-api.granola.ai"
NOTES_URL = f"{BASE_URL}/v1/notes"
API_KEY = "grn_test_key_abc123"

SAMPLE_NOTES = {
    "notes": [
        {
            "id": "not_1d3tmYTlCICgjy",
            "object": "note",
            "title": "Sprint planning",
            "owner": {"name": "Athul Rajeev", "email": "athul@test.com"},
            "created_at": "2026-04-10T09:00:00Z",
            "updated_at": "2026-04-10T10:00:00Z",
        },
        {
            "id": "not_2e4unZUmDJDhkz",
            "object": "note",
            "title": "1:1 with Sam",
            "owner": {"name": "Athul Rajeev", "email": "athul@test.com"},
            "created_at": "2026-04-09T14:00:00Z",
            "updated_at": "2026-04-09T15:00:00Z",
        },
    ],
    "hasMore": False,
    "cursor": None,
}

SAMPLE_NOTE_DETAIL = {
    "id": "not_1d3tmYTlCICgjy",
    "object": "note",
    "title": "Sprint planning",
    "owner": {"name": "Athul Rajeev", "email": "athul@test.com"},
    "created_at": "2026-04-10T09:00:00Z",
    "updated_at": "2026-04-10T10:00:00Z",
    "web_url": "https://notes.granola.ai/d/abc123",
    "calendar_event": {
        "event_title": "Sprint planning",
        "invitees": [{"email": "sam@test.com"}],
        "organiser": "athul@test.com",
        "calendar_event_id": "ev_123",
        "scheduled_start_time": "2026-04-10T09:00:00Z",
        "scheduled_end_time": "2026-04-10T10:00:00Z",
    },
    "attendees": [
        {"name": "Athul Rajeev", "email": "athul@test.com"},
        {"name": "Sam Lee", "email": "sam@test.com"},
    ],
    "folder_membership": [],
    "summary_text": "Sprint planning went well. Decided on 3 stories.",
    "summary_markdown": "## Sprint Planning\n\nDecided on **3 stories** for the sprint.",
    "transcript": [
        {
            "speaker": {"source": "microphone"},
            "text": "Let's start with the backlog.",
            "start_time": "2026-04-10T09:01:00Z",
            "end_time": "2026-04-10T09:01:30Z",
        },
        {
            "speaker": {"source": "speaker"},
            "text": "I think we should prioritize the auth work.",
            "start_time": "2026-04-10T09:01:30Z",
            "end_time": "2026-04-10T09:02:00Z",
        },
    ],
}


def _make_client():
    return GranolaClient(api_key=API_KEY)


class TestGranolaClient:
    @responses.activate
    def test_list_notes(self):
        responses.add(responses.GET, NOTES_URL, json=SAMPLE_NOTES, status=200)
        client = _make_client()
        result = client.list_notes()

        assert len(result["notes"]) == 2
        assert result["notes"][0]["title"] == "Sprint planning"
        assert result["hasMore"] is False

    @responses.activate
    def test_list_notes_sends_auth_header(self):
        responses.add(responses.GET, NOTES_URL, json=SAMPLE_NOTES, status=200)
        client = _make_client()
        client.list_notes()

        assert responses.calls[0].request.headers["Authorization"] == f"Bearer {API_KEY}"

    @responses.activate
    def test_list_notes_with_date_filter(self):
        responses.add(responses.GET, NOTES_URL, json=SAMPLE_NOTES, status=200)
        client = _make_client()
        client.list_notes(created_after="2026-04-09")

        assert "created_after=2026-04-09" in responses.calls[0].request.url

    @responses.activate
    def test_list_notes_with_page_size(self):
        responses.add(responses.GET, NOTES_URL, json=SAMPLE_NOTES, status=200)
        client = _make_client()
        client.list_notes(page_size=5)

        assert "page_size=5" in responses.calls[0].request.url

    @responses.activate
    def test_list_notes_pagination(self):
        page1 = {
            "notes": [SAMPLE_NOTES["notes"][0]],
            "hasMore": True,
            "cursor": "eyJjcmVkZW50aWFsfQ==",
        }
        page2 = {
            "notes": [SAMPLE_NOTES["notes"][1]],
            "hasMore": False,
            "cursor": None,
        }
        responses.add(responses.GET, NOTES_URL, json=page1, status=200)
        responses.add(responses.GET, NOTES_URL, json=page2, status=200)

        client = _make_client()
        all_notes = client.list_all_notes()

        assert len(all_notes) == 2
        assert all_notes[0]["title"] == "Sprint planning"
        assert all_notes[1]["title"] == "1:1 with Sam"

    @responses.activate
    def test_get_note_without_transcript(self):
        detail_no_transcript = {**SAMPLE_NOTE_DETAIL, "transcript": None}
        note_url = f"{NOTES_URL}/not_1d3tmYTlCICgjy"
        responses.add(responses.GET, note_url, json=detail_no_transcript, status=200)

        client = _make_client()
        note = client.get_note("not_1d3tmYTlCICgjy")

        assert note["title"] == "Sprint planning"
        assert note["summary_text"] == "Sprint planning went well. Decided on 3 stories."
        assert note["transcript"] is None
        assert "include" not in responses.calls[0].request.url

    @responses.activate
    def test_get_note_with_transcript(self):
        note_url = f"{NOTES_URL}/not_1d3tmYTlCICgjy"
        responses.add(responses.GET, note_url, json=SAMPLE_NOTE_DETAIL, status=200)

        client = _make_client()
        note = client.get_note("not_1d3tmYTlCICgjy", include_transcript=True)

        assert note["transcript"] is not None
        assert len(note["transcript"]) == 2
        assert note["transcript"][0]["text"] == "Let's start with the backlog."
        assert "include=transcript" in responses.calls[0].request.url

    @responses.activate
    def test_get_note_returns_attendees(self):
        note_url = f"{NOTES_URL}/not_1d3tmYTlCICgjy"
        responses.add(responses.GET, note_url, json=SAMPLE_NOTE_DETAIL, status=200)

        client = _make_client()
        note = client.get_note("not_1d3tmYTlCICgjy", include_transcript=True)

        assert len(note["attendees"]) == 2
        assert note["attendees"][1]["name"] == "Sam Lee"

    @responses.activate
    def test_get_note_returns_calendar_event(self):
        note_url = f"{NOTES_URL}/not_1d3tmYTlCICgjy"
        responses.add(responses.GET, note_url, json=SAMPLE_NOTE_DETAIL, status=200)

        client = _make_client()
        note = client.get_note("not_1d3tmYTlCICgjy")

        cal = note["calendar_event"]
        assert cal["event_title"] == "Sprint planning"
        assert cal["organiser"] == "athul@test.com"

    @responses.activate
    def test_auth_error_raises(self):
        responses.add(responses.GET, NOTES_URL, json={"error": "Unauthorized"}, status=401)
        client = _make_client()
        try:
            client.list_notes()
            assert False, "Should have raised"
        except Exception as e:
            assert "401" in str(e)

    @responses.activate
    def test_not_found_raises(self):
        note_url = f"{NOTES_URL}/not_doesnotexist00"
        responses.add(responses.GET, note_url, json={"error": "Not found"}, status=404)
        client = _make_client()
        try:
            client.get_note("not_doesnotexist00")
            assert False, "Should have raised"
        except Exception as e:
            assert "404" in str(e)

    @responses.activate
    def test_fetch_recent_meetings(self):
        responses.add(responses.GET, NOTES_URL, json=SAMPLE_NOTES, status=200)
        client = _make_client()
        meetings = client.fetch_recent_meetings(hours=24)

        assert len(meetings) == 2
        assert "created_after" in responses.calls[0].request.url

    @responses.activate
    def test_fetch_recent_meetings_extracts_fields(self):
        responses.add(responses.GET, NOTES_URL, json=SAMPLE_NOTES, status=200)
        client = _make_client()
        meetings = client.fetch_recent_meetings(hours=24)

        m = meetings[0]
        assert m["id"] == "not_1d3tmYTlCICgjy"
        assert m["title"] == "Sprint planning"
        assert m["owner_name"] == "Athul Rajeev"
        assert m["created_at"] == "2026-04-10T09:00:00Z"
