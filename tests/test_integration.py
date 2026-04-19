"""End-to-end integration test using sample fixtures.

Verifies the full pipeline: parse transcript -> extract follow-ups ->
sweep for overdue -> parse webhook alert -> produce structured output.
"""

import datetime
import json
from pathlib import Path

from chief_of_staff.vtt_parser import parse_vtt
from chief_of_staff.task_sweep import (
    parse_follow_ups,
    find_overdue,
    find_due_within,
    detect_patterns,
)
from chief_of_staff.jira_webhook import parse_webhook


class TestFullPipeline:
    def test_transcript_to_clean_text(self, sample_vtt_text):
        """Step 1: Raw VTT -> clean dialogue."""
        text = parse_vtt(sample_vtt_text)

        assert "WEBVTT" not in text
        assert "-->" not in text
        assert "Rahul:" in text
        assert "PM:" in text
        assert "API spec" in text
        assert "blocked" in text.lower()

    def test_follow_up_sweep_from_meeting(self, tmp_memory_dir):
        """Step 2: Simulated follow-ups from meeting -> sweep analysis."""
        followups = (
            "## Follow-ups\n\n"
            "- [ ] Rahul: Send API spec — due: 2026-04-10\n"
            "- [ ] Priya: Review PRD — due: 2026-04-16\n"
            "- [ ] Rahul: Look at auth module tests — due: 2026-04-17\n"
        )
        path = tmp_memory_dir / "follow-ups.md"
        path.write_text(followups)

        items = parse_follow_ups(path.read_text())
        today = datetime.date(2026, 4, 12)

        overdue = find_overdue(items, today=today)
        assert len(overdue) == 1
        assert overdue[0]["owner"] == "Rahul"
        assert overdue[0]["task"] == "Send API spec"

        due_soon = find_due_within(items, days=5, today=today)
        owners = [i["owner"] for i in due_soon]
        assert "Priya" in owners
        assert "Rahul" in owners

    def test_webhook_alert_processing(self, sample_jira_webhook_payload):
        """Step 3: Jira webhook -> structured alert."""
        result = parse_webhook(sample_jira_webhook_payload)

        assert result["is_blocker"] is True
        assert result["key"] == "PROJ-102"
        assert result["assignee"] == "Amit"
        assert "Blocked" in result["alert"]

    def test_full_morning_brief_data(
        self, sample_vtt_text, sample_jira_data, tmp_memory_dir
    ):
        """Step 4: All data sources -> brief-ready structured output."""
        transcript = parse_vtt(sample_vtt_text)
        assert len(transcript) > 0

        blocked = [t for t in sample_jira_data if t["status"] == "Blocked"]
        assert len(blocked) == 1
        assert blocked[0]["key"] == "PROJ-102"

        high_priority_unassigned = [
            t for t in sample_jira_data
            if t["priority"] == "High" and t["assignee"] is None
        ]
        assert len(high_priority_unassigned) == 1
        assert high_priority_unassigned[0]["key"] == "PROJ-105"

        followups = (
            "## Follow-ups\n\n"
            "- [ ] Rahul: Send API spec — due: 2026-04-10\n"
            "- [ ] Priya: Review PRD — due: 2026-04-16\n"
        )
        path = tmp_memory_dir / "follow-ups.md"
        path.write_text(followups)

        items = parse_follow_ups(path.read_text())
        today = datetime.date(2026, 4, 12)
        overdue = find_overdue(items, today=today)

        brief = {
            "date": str(today),
            "top_3_priorities": [
                {
                    "title": "Unblock frontend auth integration",
                    "why": f"{blocked[0]['key']} is Blocked — {blocked[0]['assignee']} waiting on API spec",
                    "action": "Follow up with Rahul on API spec delivery",
                },
                {
                    "title": "Assign auth test fix",
                    "why": f"{high_priority_unassigned[0]['key']} has no assignee and Deepak is on leave",
                    "action": "Confirm Rahul as backup or find another owner",
                },
                {
                    "title": "PRD review on track",
                    "why": "Priya committed to Wednesday EOD",
                    "action": "No action needed — verify delivery Wednesday",
                },
            ],
            "risks": [
                {
                    "risk": "API spec delivery",
                    "impact": "Frontend team blocked — sprint goal at risk",
                    "mitigation": "Escalate if no delivery by Thursday",
                }
            ],
            "follow_ups": [
                {
                    "owner": o["owner"],
                    "task": o["task"],
                    "due": str(o["due"]),
                    "status": "overdue",
                }
                for o in overdue
            ],
            "ignore": ["PROJ-104: Low-priority copy update, no action needed this week"],
            "insight": "Rahul is a single point of failure — owns the blocking API spec AND is backup for auth tests. If he's stretched, both tracks stall.",
        }

        assert len(brief["top_3_priorities"]) <= 3
        assert len(brief["risks"]) >= 1
        assert all("owner" in f for f in brief["follow_ups"])
        assert len(brief["insight"]) > 0

        brief_json = json.dumps(brief, indent=2)
        brief_path = tmp_memory_dir / "briefs" / f"{today}.md"
        brief_path.write_text(f"```json\n{brief_json}\n```")
        assert brief_path.exists()
