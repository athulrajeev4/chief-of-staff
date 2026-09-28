"""Tests for config loader — schema validation, feature flags, file discovery."""

from __future__ import annotations

import os
import textwrap
from pathlib import Path

import pytest
import yaml

from chief_of_staff.config import (
    Config,
    ConfigError,
    FeaturesConfig,
    find_config_path,
    load_config,
    load_config_optional,
    parse_config,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

MINIMAL_CONFIG = {"user": {"name": "Test User"}}

FULL_CONFIG = {
    "user": {
        "name": "Athul Rajeev",
        "role": "AI Product Manager",
        "company": "Example Corp",
        "timezone": "Asia/Kolkata",
    },
    "features": {
        "sprint_tracking": True,
        "customer_feedback": True,
        "competitive_intel": False,
        "confluence": True,
        "roadmap_jpd": False,
        "decision_log": True,
    },
    "integrations": {
        "meetings": "granola",
        "tickets": "jira",
        "docs": "confluence",
        "messaging": "telegram",
    },
    "jira": {
        "projects": ["PROJ"],
        "team_field": "customfield_10100",
        "teams": ["AI Employee", "XBert"],
        "blocker_statuses": ["Blocked", "On Hold"],
        "customer_feedback": {
            "issue_types": [
                {"name": "SUPPORT", "label": "Early Adopter Support", "signal_type": "support"},
                {"name": "FEEDBACK", "label": "Voice of Customer", "signal_type": "feedback"},
            ],
            "projects": ["PROJ"],
        },
    },
    "confluence": {
        "spaces": ["AI", "PRODUCT"],
        "labels": {"prds": "prd", "competitive": "competitive-intel"},
    },
    "jpd": {
        "project": "JPD",
        "fields": {"impact": "customfield_10200", "effort": "customfield_10201"},
    },
    "competitors": [
        {
            "name": "Intercom",
            "segments": ["AI Support"],
            "urls": {"changelog": "https://intercom.com/changes"},
        },
    ],
    "delivery": {
        "morning_brief": "07:00",
        "sprint_update": "08:30",
    },
}


# ---------------------------------------------------------------------------
# parse_config — validation
# ---------------------------------------------------------------------------

class TestParseConfig:
    def test_minimal_config(self):
        cfg = parse_config(MINIMAL_CONFIG)
        assert cfg.user.name == "Test User"
        assert cfg.user.company == ""
        assert cfg.user.timezone == "UTC"

    def test_full_config(self):
        cfg = parse_config(FULL_CONFIG)
        assert cfg.user.name == "Athul Rajeev"
        assert cfg.user.company == "Example Corp"
        assert cfg.user.timezone == "Asia/Kolkata"

    def test_missing_user_raises(self):
        with pytest.raises(ConfigError, match="'user' section is required"):
            parse_config({})

    def test_missing_user_name_raises(self):
        with pytest.raises(ConfigError, match="user.name is required"):
            parse_config({"user": {"company": "Acme"}})

    def test_non_dict_raises(self):
        with pytest.raises(ConfigError, match="Config must be a YAML mapping"):
            parse_config("not a dict")  # type: ignore[arg-type]

    def test_source_path_preserved(self):
        p = Path("/tmp/test.yaml")
        cfg = parse_config(MINIMAL_CONFIG, source_path=p)
        assert cfg._source_path == p


# ---------------------------------------------------------------------------
# Feature flags
# ---------------------------------------------------------------------------

class TestFeatureFlags:
    def test_defaults_to_false(self):
        cfg = parse_config(MINIMAL_CONFIG)
        assert cfg.features.sprint_tracking is False
        assert cfg.features.customer_feedback is False
        assert cfg.features.competitive_intel is False
        assert cfg.features.confluence is False
        assert cfg.features.roadmap_jpd is False
        assert cfg.features.decision_log is False

    def test_explicit_flags(self):
        cfg = parse_config(FULL_CONFIG)
        assert cfg.features.sprint_tracking is True
        assert cfg.features.customer_feedback is True
        assert cfg.features.competitive_intel is False
        assert cfg.features.confluence is True
        assert cfg.features.roadmap_jpd is False
        assert cfg.features.decision_log is True

    def test_empty_features_section(self):
        raw = {**MINIMAL_CONFIG, "features": {}}
        cfg = parse_config(raw)
        assert cfg.features == FeaturesConfig()

    def test_partial_features(self):
        raw = {**MINIMAL_CONFIG, "features": {"sprint_tracking": True}}
        cfg = parse_config(raw)
        assert cfg.features.sprint_tracking is True
        assert cfg.features.customer_feedback is False


# ---------------------------------------------------------------------------
# Jira config
# ---------------------------------------------------------------------------

class TestJiraConfig:
    def test_full_jira(self):
        cfg = parse_config(FULL_CONFIG)
        assert cfg.jira.projects == ["PROJ"]
        assert cfg.jira.team_field == "customfield_10100"
        assert cfg.jira.teams == ["AI Employee", "XBert"]
        assert cfg.jira.blocker_statuses == ["Blocked", "On Hold"]

    def test_customer_feedback_issue_types(self):
        cfg = parse_config(FULL_CONFIG)
        fb = cfg.jira.customer_feedback
        assert len(fb.issue_types) == 2
        assert fb.issue_types[0].name == "SUPPORT"
        assert fb.issue_types[0].signal_type == "support"
        assert fb.issue_types[1].name == "FEEDBACK"
        assert fb.issue_types[1].signal_type == "feedback"
        assert fb.projects == ["PROJ"]

    def test_missing_jira_uses_defaults(self):
        cfg = parse_config(MINIMAL_CONFIG)
        assert cfg.jira.projects == []
        assert cfg.jira.teams == []
        assert cfg.jira.blocker_statuses == ["Blocked"]

    def test_jira_without_feedback(self):
        raw = {**MINIMAL_CONFIG, "jira": {"projects": ["PROJ"]}}
        cfg = parse_config(raw)
        assert cfg.jira.projects == ["PROJ"]
        assert cfg.jira.customer_feedback.issue_types == []


# ---------------------------------------------------------------------------
# Competitors
# ---------------------------------------------------------------------------

class TestCompetitors:
    def test_parses_competitors(self):
        cfg = parse_config(FULL_CONFIG)
        assert len(cfg.competitors) == 1
        assert cfg.competitors[0].name == "Intercom"
        assert cfg.competitors[0].segments == ["AI Support"]
        assert "changelog" in cfg.competitors[0].urls

    def test_no_competitors(self):
        cfg = parse_config(MINIMAL_CONFIG)
        assert cfg.competitors == []

    def test_skips_malformed_competitors(self):
        raw = {**MINIMAL_CONFIG, "competitors": [{"no_name": True}, {"name": "Valid"}]}
        cfg = parse_config(raw)
        assert len(cfg.competitors) == 1
        assert cfg.competitors[0].name == "Valid"


# ---------------------------------------------------------------------------
# Other sections
# ---------------------------------------------------------------------------

class TestOtherSections:
    def test_confluence(self):
        cfg = parse_config(FULL_CONFIG)
        assert cfg.confluence.spaces == ["AI", "PRODUCT"]
        assert cfg.confluence.labels["prds"] == "prd"

    def test_jpd(self):
        cfg = parse_config(FULL_CONFIG)
        assert cfg.jpd.project == "JPD"
        assert cfg.jpd.fields["impact"] == "customfield_10200"

    def test_integrations(self):
        cfg = parse_config(FULL_CONFIG)
        assert cfg.integrations.meetings == "granola"
        assert cfg.integrations.tickets == "jira"

    def test_delivery(self):
        cfg = parse_config(FULL_CONFIG)
        assert cfg.delivery.morning_brief == "07:00"
        assert cfg.delivery.sprint_update == "08:30"

    def test_defaults_for_missing_sections(self):
        cfg = parse_config(MINIMAL_CONFIG)
        assert cfg.integrations.meetings == "granola"
        assert cfg.confluence.spaces == []
        assert cfg.jpd.project == ""
        assert cfg.delivery.morning_brief == "07:00"


# ---------------------------------------------------------------------------
# File discovery
# ---------------------------------------------------------------------------

class TestFindConfigPath:
    def test_env_var_takes_priority(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "custom.yaml"
        cfg_file.write_text(yaml.dump(MINIMAL_CONFIG))
        monkeypatch.setenv("CHIEF_OF_STAFF_CONFIG", str(cfg_file))
        assert find_config_path() == cfg_file

    def test_env_var_nonexistent_returns_none(self, monkeypatch):
        monkeypatch.setenv("CHIEF_OF_STAFF_CONFIG", "/nonexistent/path.yaml")
        assert find_config_path() is None

    def test_cwd_yaml(self, tmp_path, monkeypatch):
        monkeypatch.delenv("CHIEF_OF_STAFF_CONFIG", raising=False)
        monkeypatch.chdir(tmp_path)
        cfg_file = tmp_path / "chief-of-staff.yaml"
        cfg_file.write_text(yaml.dump(MINIMAL_CONFIG))
        assert find_config_path() == cfg_file

    def test_cwd_yml_variant(self, tmp_path, monkeypatch):
        monkeypatch.delenv("CHIEF_OF_STAFF_CONFIG", raising=False)
        monkeypatch.chdir(tmp_path)
        cfg_file = tmp_path / "chief-of-staff.yml"
        cfg_file.write_text(yaml.dump(MINIMAL_CONFIG))
        assert find_config_path() == cfg_file

    def test_home_dir_fallback(self, tmp_path, monkeypatch):
        monkeypatch.delenv("CHIEF_OF_STAFF_CONFIG", raising=False)
        monkeypatch.chdir(tmp_path)
        home_cfg = tmp_path / ".chief-of-staff" / "config.yaml"
        home_cfg.parent.mkdir()
        home_cfg.write_text(yaml.dump(MINIMAL_CONFIG))
        monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
        assert find_config_path() == home_cfg

    def test_no_config_returns_none(self, tmp_path, monkeypatch):
        monkeypatch.delenv("CHIEF_OF_STAFF_CONFIG", raising=False)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
        assert find_config_path() is None


# ---------------------------------------------------------------------------
# load_config / load_config_optional
# ---------------------------------------------------------------------------

class TestLoadConfig:
    def test_load_from_file(self, tmp_path):
        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text(yaml.dump(FULL_CONFIG))
        cfg = load_config(cfg_file)
        assert cfg.user.name == "Athul Rajeev"
        assert cfg._source_path == cfg_file

    def test_load_invalid_yaml(self, tmp_path):
        cfg_file = tmp_path / "bad.yaml"
        cfg_file.write_text("{{invalid yaml")
        with pytest.raises(ConfigError, match="Invalid YAML"):
            load_config(cfg_file)

    def test_load_no_file_raises(self, tmp_path, monkeypatch):
        monkeypatch.delenv("CHIEF_OF_STAFF_CONFIG", raising=False)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
        with pytest.raises(ConfigError, match="No config file found"):
            load_config()

    def test_optional_returns_none_when_missing(self, tmp_path, monkeypatch):
        monkeypatch.delenv("CHIEF_OF_STAFF_CONFIG", raising=False)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
        assert load_config_optional() is None

    def test_optional_returns_config_when_present(self, tmp_path, monkeypatch):
        monkeypatch.delenv("CHIEF_OF_STAFF_CONFIG", raising=False)
        cfg_file = tmp_path / "chief-of-staff.yaml"
        cfg_file.write_text(yaml.dump(MINIMAL_CONFIG))
        monkeypatch.chdir(tmp_path)
        cfg = load_config_optional()
        assert cfg is not None
        assert cfg.user.name == "Test User"


# ---------------------------------------------------------------------------
# Round-trip: load the real project config file
# ---------------------------------------------------------------------------

class TestRealConfig:
    def test_load_project_config(self):
        project_root = Path(__file__).resolve().parent.parent
        cfg_file = project_root / "chief-of-staff.yaml"
        if not cfg_file.exists():
            pytest.skip("No chief-of-staff.yaml in project root")
        cfg = load_config(cfg_file)
        assert cfg.user.name == "Athul Rajeev"
        assert cfg.user.company == "Example Corp"
        assert cfg.features.sprint_tracking is True
        assert len(cfg.competitors) >= 2
        assert cfg.jira.customer_feedback.issue_types[0].name == "SUPPORT"
