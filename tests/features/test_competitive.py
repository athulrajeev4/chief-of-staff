"""Tests for competitive intelligence feature."""

from __future__ import annotations

import pytest

from chief_of_staff.config import CompetitorConfig
from chief_of_staff.features.competitive.monitor import CompetitiveMonitor


COMPETITORS = [
    CompetitorConfig(
        name="Intercom",
        segments=["AI Support"],
        urls={"changelog": "https://intercom.com/changes", "blog": "https://intercom.com/blog"},
    ),
    CompetitorConfig(
        name="Five9",
        segments=["Contact Center"],
        urls={"blog": "https://five9.com/blog"},
    ),
    CompetitorConfig(
        name="RingCentral",
        segments=["UC/UCaaS"],
        urls={"changelog": "https://ringcentral.com/whats-new"},
    ),
]


class TestCompetitiveMonitor:
    def test_list_competitors(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        result = monitor.list_competitors()
        assert len(result) == 3
        assert result[0]["name"] == "Intercom"
        assert result[0]["segments"] == ["AI Support"]

    def test_get_competitor_found(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        result = monitor.get_competitor("Intercom")
        assert result is not None
        assert result["name"] == "Intercom"

    def test_get_competitor_case_insensitive(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        result = monitor.get_competitor("intercom")
        assert result is not None
        assert result["name"] == "Intercom"

    def test_get_competitor_not_found(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        assert monitor.get_competitor("Nonexistent") is None

    def test_scan_targets_all(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        targets = monitor.get_scan_targets()
        assert len(targets) == 4  # 2 + 1 + 1

    def test_scan_targets_single(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        targets = monitor.get_scan_targets("Five9")
        assert len(targets) == 1
        assert targets[0]["competitor"] == "Five9"
        assert targets[0]["type"] == "blog"

    def test_scan_targets_not_found(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        targets = monitor.get_scan_targets("Nobody")
        assert targets == []

    def test_scan_summary_structure(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        summary = monitor.scan_summary()
        assert summary["total_targets"] == 4
        assert "Intercom" in summary["competitors"]
        assert "timestamp" in summary

    def test_scan_summary_single(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        summary = monitor.scan_summary("Intercom")
        assert summary["total_targets"] == 2
        assert summary["competitors"] == ["Intercom"]

    def test_empty_competitors(self):
        monitor = CompetitiveMonitor([])
        assert monitor.list_competitors() == []
        assert monitor.get_scan_targets() == []
        assert monitor.scan_summary()["total_targets"] == 0


class TestURLValidation:
    def test_valid_https_url(self):
        assert CompetitiveMonitor.validate_url("https://intercom.com/changes") is True

    def test_valid_http_url(self):
        assert CompetitiveMonitor.validate_url("http://example.com") is True

    def test_invalid_no_scheme(self):
        assert CompetitiveMonitor.validate_url("intercom.com/changes") is False

    def test_invalid_empty(self):
        assert CompetitiveMonitor.validate_url("") is False

    def test_invalid_ftp_scheme(self):
        assert CompetitiveMonitor.validate_url("ftp://example.com") is False

    def test_validate_all_urls_clean(self):
        monitor = CompetitiveMonitor(COMPETITORS)
        invalid = monitor.validate_all_urls()
        assert invalid == []

    def test_validate_all_urls_with_bad(self):
        bad_comp = CompetitorConfig(name="Bad", urls={"blog": "not-a-url"})
        monitor = CompetitiveMonitor([bad_comp])
        invalid = monitor.validate_all_urls()
        assert len(invalid) == 1
        assert invalid[0]["competitor"] == "Bad"
