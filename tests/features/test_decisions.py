"""Tests for decision log feature."""

from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta

import pytest

from chief_of_staff.features.decisions.store import DecisionStore


@pytest.fixture
def store(tmp_path):
    return DecisionStore(tmp_path)


class TestDecisionStore:
    def test_append_creates_file(self, store):
        store.append({"what": "Use PostgreSQL", "who": "Alice"})
        assert store.count() == 1

    def test_append_returns_record(self, store):
        record = store.append({"what": "Use Kafka", "who": "Bob", "context": "Need streaming"})
        assert record["what"] == "Use Kafka"
        assert record["who"] == "Bob"
        assert record["context"] == "Need streaming"
        assert "timestamp" in record

    def test_append_multiple(self, store):
        store.append({"what": "Decision A"})
        store.append({"what": "Decision B"})
        store.append({"what": "Decision C"})
        assert store.count() == 3

    def test_list_all(self, store):
        store.append({"what": "D1", "who": "Alice"})
        store.append({"what": "D2", "who": "Bob"})
        decisions = store.list_decisions()
        assert len(decisions) == 2
        assert decisions[0]["what"] == "D1"
        assert decisions[1]["what"] == "D2"

    def test_list_empty(self, store):
        assert store.list_decisions() == []

    def test_list_with_days_filter(self, store):
        old_ts = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        recent_ts = datetime.now(timezone.utc).isoformat()

        store.append({"what": "Old decision", "timestamp": old_ts})
        store.append({"what": "Recent decision", "timestamp": recent_ts})

        recent = store.list_decisions(days=7)
        assert len(recent) == 1
        assert recent[0]["what"] == "Recent decision"

    def test_count_empty(self, store):
        assert store.count() == 0

    def test_creates_decisions_dir(self, tmp_path):
        store = DecisionStore(tmp_path / "new_memory")
        assert (tmp_path / "new_memory" / "decisions").is_dir()

    def test_preserves_alternatives(self, store):
        record = store.append({
            "what": "Use REST over GraphQL",
            "alternatives": ["GraphQL", "gRPC"],
        })
        assert record["alternatives"] == ["GraphQL", "gRPC"]

    def test_preserves_source(self, store):
        record = store.append({
            "what": "Ship v2 in Q3",
            "source": "Roadmap meeting 2024-04-15",
        })
        assert record["source"] == "Roadmap meeting 2024-04-15"

    def test_jsonl_format(self, store):
        store.append({"what": "D1"})
        store.append({"what": "D2"})
        lines = (store._log_file).read_text().strip().splitlines()
        assert len(lines) == 2
        for line in lines:
            parsed = json.loads(line)
            assert "what" in parsed


class TestDecisionSearch:
    def test_search_by_what(self, store):
        store.append({"what": "Use PostgreSQL for auth service"})
        store.append({"what": "Use Redis for caching"})
        results = store.search("PostgreSQL")
        assert len(results) == 1
        assert "PostgreSQL" in results[0]["what"]

    def test_search_by_who(self, store):
        store.append({"what": "Decision A", "who": "Alice"})
        store.append({"what": "Decision B", "who": "Bob"})
        results = store.search("Alice")
        assert len(results) == 1

    def test_search_by_context(self, store):
        store.append({"what": "Use REST", "context": "Need backward compatibility"})
        store.append({"what": "Use gRPC", "context": "Low latency required"})
        results = store.search("backward")
        assert len(results) == 1

    def test_search_case_insensitive(self, store):
        store.append({"what": "Use Kafka"})
        results = store.search("kafka")
        assert len(results) == 1

    def test_search_in_alternatives(self, store):
        store.append({"what": "Use REST", "alternatives": ["GraphQL", "gRPC"]})
        results = store.search("GraphQL")
        assert len(results) == 1

    def test_search_no_results(self, store):
        store.append({"what": "Some decision"})
        results = store.search("nonexistent")
        assert results == []

    def test_search_with_days_filter(self, store):
        old_ts = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        recent_ts = datetime.now(timezone.utc).isoformat()
        store.append({"what": "Old Kafka decision", "timestamp": old_ts})
        store.append({"what": "Recent Kafka decision", "timestamp": recent_ts})
        results = store.search("Kafka", days=7)
        assert len(results) == 1
        assert "Recent" in results[0]["what"]
