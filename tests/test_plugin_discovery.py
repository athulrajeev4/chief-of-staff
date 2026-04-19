"""Tests for plugin discovery — verify feature modules load/skip based on config flags."""

from __future__ import annotations

import argparse

from chief_of_staff.cli import FEATURE_MODULES, _register_feature_commands
from chief_of_staff.config import parse_config


MINIMAL_RAW = {"user": {"name": "Test User"}}

ALL_FEATURES_RAW = {
    "user": {"name": "Test User"},
    "features": {
        "sprint_tracking": True,
        "customer_feedback": True,
        "competitive_intel": True,
        "confluence": True,
        "roadmap_jpd": True,
        "decision_log": True,
    },
    "jira": {"teams": ["Core"], "team_field": "cf_1"},
    "competitors": [{"name": "Acme", "urls": {}}],
    "jpd": {"project": "JPD"},
}

PARTIAL_FEATURES_RAW = {
    "user": {"name": "Test User"},
    "features": {
        "sprint_tracking": True,
        "customer_feedback": False,
        "competitive_intel": False,
        "confluence": False,
        "roadmap_jpd": False,
        "decision_log": True,
    },
    "jira": {"teams": ["Core"], "team_field": "cf_1"},
}


def _collect_subcommands(config) -> set[str]:
    """Register feature commands and return the set of subcommand names."""
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command")
    _register_feature_commands(sub, config)
    return set(sub.choices.keys()) if sub.choices else set()


class TestPluginDiscovery:
    def test_no_features_no_commands(self):
        config = parse_config(MINIMAL_RAW)
        commands = _collect_subcommands(config)
        assert commands == set()

    def test_all_features_register_all_commands(self):
        config = parse_config(ALL_FEATURES_RAW)
        commands = _collect_subcommands(config)
        assert "sprint-status" in commands
        assert "feedback-summary" in commands
        assert "competitive-scan" in commands
        assert "confluence-search" in commands
        assert "confluence-page" in commands
        assert "roadmap-ideas" in commands
        assert "decisions" in commands

    def test_partial_features_selective_commands(self):
        config = parse_config(PARTIAL_FEATURES_RAW)
        commands = _collect_subcommands(config)
        assert "sprint-status" in commands
        assert "decisions" in commands
        assert "feedback-summary" not in commands
        assert "competitive-scan" not in commands
        assert "confluence-search" not in commands
        assert "roadmap-ideas" not in commands

    def test_none_config_no_crash(self):
        commands = _collect_subcommands(None)
        assert commands == set()

    def test_feature_module_paths_importable(self):
        """All listed module paths should be importable when the feature code exists."""
        import importlib
        for flag, path in FEATURE_MODULES.items():
            mod = importlib.import_module(path)
            assert hasattr(mod, "register_commands"), f"{path} missing register_commands"
