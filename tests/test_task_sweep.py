import datetime
from pathlib import Path

from chief_of_staff.task_sweep import (
    parse_follow_ups,
    find_overdue,
    find_due_within,
    detect_patterns,
)


SAMPLE_FOLLOWUPS = """\
## Follow-ups

- [ ] Rahul: Send API spec — due: 2026-04-10
- [ ] Priya: Review PRD — due: 2026-04-16
- [x] Amit: Fix deployment script — due: 2026-04-08
- [ ] Neha: Update onboarding copy — due: 2026-04-14
"""

TODAY = datetime.date(2026, 4, 12)


class TestParseFollowUps:
    def test_parses_items(self):
        items = parse_follow_ups(SAMPLE_FOLLOWUPS)
        assert len(items) == 4

    def test_extracts_fields(self):
        items = parse_follow_ups(SAMPLE_FOLLOWUPS)
        rahul = [i for i in items if i["owner"] == "Rahul"][0]
        assert rahul["task"] == "Send API spec"
        assert rahul["due"] == datetime.date(2026, 4, 10)
        assert rahul["done"] is False

    def test_marks_completed(self):
        items = parse_follow_ups(SAMPLE_FOLLOWUPS)
        amit = [i for i in items if i["owner"] == "Amit"][0]
        assert amit["done"] is True


class TestFindOverdue:
    def test_finds_overdue_incomplete(self):
        items = parse_follow_ups(SAMPLE_FOLLOWUPS)
        overdue = find_overdue(items, today=TODAY)
        owners = [i["owner"] for i in overdue]
        assert "Rahul" in owners
        assert "Amit" not in owners  # completed, skip

    def test_excludes_future_items(self):
        items = parse_follow_ups(SAMPLE_FOLLOWUPS)
        overdue = find_overdue(items, today=TODAY)
        owners = [i["owner"] for i in overdue]
        assert "Priya" not in owners

    def test_empty_list(self):
        assert find_overdue([], today=TODAY) == []


class TestFindDueWithin:
    def test_finds_items_due_in_range(self):
        items = parse_follow_ups(SAMPLE_FOLLOWUPS)
        soon = find_due_within(items, days=3, today=TODAY)
        owners = [i["owner"] for i in soon]
        assert "Neha" in owners

    def test_excludes_completed(self):
        items = parse_follow_ups(SAMPLE_FOLLOWUPS)
        soon = find_due_within(items, days=30, today=TODAY)
        owners = [i["owner"] for i in soon]
        assert "Amit" not in owners


class TestDetectPatterns:
    def test_flags_repeat_offenders(self):
        repeated = """\
## Follow-ups

- [ ] Rahul: Task A — due: 2026-04-01
- [ ] Rahul: Task B — due: 2026-04-05
- [ ] Rahul: Task C — due: 2026-04-08
- [ ] Priya: Task D — due: 2026-04-01
"""
        items = parse_follow_ups(repeated)
        overdue = find_overdue(items, today=TODAY)
        patterns = detect_patterns(overdue)
        assert any(p["owner"] == "Rahul" and p["count"] >= 2 for p in patterns)

    def test_empty_input(self):
        assert detect_patterns([]) == []


class TestFromFile:
    def test_parses_from_file(self, tmp_memory_dir):
        followups_path = tmp_memory_dir / "follow-ups.md"
        followups_path.write_text(SAMPLE_FOLLOWUPS)
        text = followups_path.read_text()
        items = parse_follow_ups(text)
        assert len(items) == 4

    def test_handles_empty_file(self, tmp_memory_dir):
        followups_path = tmp_memory_dir / "follow-ups.md"
        followups_path.write_text("")
        items = parse_follow_ups(followups_path.read_text())
        assert items == []

    def test_handles_malformed_file(self, tmp_memory_dir):
        followups_path = tmp_memory_dir / "follow-ups.md"
        followups_path.write_text("This is not a follow-ups file.\nJust random text.")
        items = parse_follow_ups(followups_path.read_text())
        assert items == []
