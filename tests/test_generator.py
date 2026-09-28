"""Tests for workspace generator — template rendering and file generation."""

from __future__ import annotations

from pathlib import Path

import pytest

from chief_of_staff.config import Config, parse_config
from chief_of_staff.generator import (
    CORE_SKILLS,
    FEATURE_MEMORY_DIRS,
    FEATURE_SKILLS,
    MEMORY_DIRS,
    generate_workspace,
    render_template,
)


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

MINIMAL_RAW = {"user": {"name": "Test User"}}

FULL_RAW = {
    "user": {
        "name": "Athul Rajeev",
        "role": "AI Product Manager",
        "company": "Example Corp",
        "timezone": "Asia/Kolkata",
    },
    "features": {
        "sprint_tracking": True,
        "customer_feedback": True,
        "competitive_intel": True,
        "confluence": True,
        "roadmap_jpd": True,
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
        "customer_digest": "monday 08:00",
        "competitive_scan": "daily 09:00",
    },
}

PARTIAL_RAW = {
    "user": {"name": "Jane PM", "company": "Acme"},
    "features": {
        "sprint_tracking": True,
        "customer_feedback": False,
        "competitive_intel": False,
        "confluence": False,
        "roadmap_jpd": False,
        "decision_log": True,
    },
    "jira": {
        "teams": ["Core"],
    },
}


@pytest.fixture
def minimal_config() -> Config:
    return parse_config(MINIMAL_RAW)


@pytest.fixture
def full_config() -> Config:
    return parse_config(FULL_RAW)


@pytest.fixture
def partial_config() -> Config:
    return parse_config(PARTIAL_RAW)


# ---------------------------------------------------------------------------
# render_template — individual template rendering
# ---------------------------------------------------------------------------

class TestRenderTemplate:
    def test_user_template_minimal(self, minimal_config):
        out = render_template("USER.md.j2", minimal_config)
        assert "Test User" in out

    def test_user_template_full(self, full_config):
        out = render_template("USER.md.j2", full_config)
        assert "Athul Rajeev" in out
        assert "AI Product Manager" in out
        assert "Example Corp" in out

    def test_agents_minimal_has_core_programs(self, minimal_config):
        out = render_template("AGENTS.md.j2", minimal_config)
        assert "Program 1: Morning Brief" in out
        assert "Program 2: Meeting Processing" in out
        assert "Program 3: Follow-up Tracking" in out
        assert "Program 4: Kaizen" in out

    def test_agents_minimal_excludes_feature_programs(self, minimal_config):
        out = render_template("AGENTS.md.j2", minimal_config)
        assert "Sprint Tracking" not in out
        assert "Customer Feedback" not in out
        assert "Competitive Intelligence" not in out

    def test_agents_full_includes_all_programs(self, full_config):
        out = render_template("AGENTS.md.j2", full_config)
        assert "Sprint Tracking" in out
        assert "Customer Feedback" in out
        assert "Competitive Intelligence" in out
        assert "Documentation Sync" in out
        assert "Roadmap Tracking" in out
        assert "Decision Log" in out

    def test_agents_full_has_team_names(self, full_config):
        out = render_template("AGENTS.md.j2", full_config)
        assert "AI Employee" in out or "XBert" in out

    def test_agents_partial_selective_programs(self, partial_config):
        out = render_template("AGENTS.md.j2", partial_config)
        assert "Sprint Tracking" in out
        assert "Decision Log" in out
        assert "Customer Feedback" not in out
        assert "Competitive Intelligence" not in out

    def test_tools_minimal_has_core_commands(self, minimal_config):
        out = render_template("TOOLS.md.j2", minimal_config)
        assert "fetch-meetings" in out
        assert "fetch-jira" in out
        assert "task-sweep" in out

    def test_tools_minimal_excludes_feature_commands(self, minimal_config):
        out = render_template("TOOLS.md.j2", minimal_config)
        assert "sprint-status" not in out
        assert "feedback-summary" not in out

    def test_tools_full_includes_feature_commands(self, full_config):
        out = render_template("TOOLS.md.j2", full_config)
        assert "sprint-status" in out
        assert "feedback-summary" in out
        assert "competitive-scan" in out
        assert "confluence-search" in out
        assert "roadmap-ideas" in out
        assert "decisions" in out

    def test_heartbeat_minimal_has_core_tasks(self, minimal_config):
        out = render_template("HEARTBEAT.md.j2", minimal_config)
        assert "jira-blocker-scan" in out
        assert "meeting-check" in out
        assert "follow-up-radar" in out

    def test_heartbeat_full_includes_feature_tasks(self, full_config):
        out = render_template("HEARTBEAT.md.j2", full_config)
        assert "sprint-check" in out
        assert "competitive-scan" in out
        assert "feedback-pulse" in out

    def test_boot_minimal(self, minimal_config):
        out = render_template("BOOT.md.j2", minimal_config)
        assert "task-sweep" in out
        assert "fetch-meetings" in out
        assert "sprint-status" not in out

    def test_boot_full(self, full_config):
        out = render_template("BOOT.md.j2", full_config)
        assert "sprint-status" in out
        assert "competitive-scan" in out

    def test_memory_minimal(self, minimal_config):
        out = render_template("MEMORY.md.j2", minimal_config)
        assert "Active Priorities" in out
        assert "Sprint Status" not in out

    def test_memory_full(self, full_config):
        out = render_template("MEMORY.md.j2", full_config)
        assert "Sprint Status" in out
        assert "Competitive Landscape" in out
        assert "Customer Signals" in out

    def test_identity(self, minimal_config):
        out = render_template("IDENTITY.md.j2", minimal_config)
        assert "Operator" in out

    def test_soul(self, minimal_config):
        out = render_template("SOUL.md.j2", minimal_config)
        assert "Chief of Staff" in out

    def test_openclaw_json_minimal(self, minimal_config):
        out = render_template("openclaw.json.j2", minimal_config)
        assert "chief-of-staff-fetch" in out
        assert "sprint-tracker" not in out

    def test_openclaw_json_full(self, full_config):
        out = render_template("openclaw.json.j2", full_config)
        assert "sprint-tracker" in out
        assert "customer-signals" in out
        assert "competitive-intel" in out

    def test_agents_redlines_jira_readonly(self, full_config):
        out = render_template("AGENTS.md.j2", full_config)
        assert "Jira is READ-ONLY" in out

    def test_agents_redlines_confluence_readonly(self, full_config):
        out = render_template("AGENTS.md.j2", full_config)
        assert "Confluence is READ-ONLY" in out

    def test_agents_redlines_jpd_readonly(self, full_config):
        out = render_template("AGENTS.md.j2", full_config)
        assert "JPD is READ-ONLY" in out


# ---------------------------------------------------------------------------
# generate_workspace — full workspace generation
# ---------------------------------------------------------------------------

class TestGenerateWorkspace:
    def test_creates_output_dir(self, minimal_config, tmp_path):
        out = tmp_path / "workspace"
        generate_workspace(minimal_config, out)
        assert out.is_dir()

    def test_generates_all_core_files(self, minimal_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(minimal_config, out)
        expected = [
            "AGENTS.md", "BOOT.md", "HEARTBEAT.md", "IDENTITY.md",
            "MEMORY.md", "SOUL.md", "TOOLS.md", "USER.md", "openclaw.json",
        ]
        for f in expected:
            assert (out / f).exists(), f"Missing {f}"
            assert f in result["files"]

    def test_creates_core_memory_dirs(self, minimal_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(minimal_config, out)
        for dirname in MEMORY_DIRS:
            assert (out / "memory" / dirname).is_dir()
            assert dirname in result["memory_dirs"]

    def test_creates_followups_file(self, minimal_config, tmp_path):
        out = tmp_path / "workspace"
        generate_workspace(minimal_config, out)
        assert (out / "memory" / "follow-ups.md").exists()

    def test_minimal_config_no_feature_memory(self, minimal_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(minimal_config, out)
        for dirname in FEATURE_MEMORY_DIRS.values():
            assert dirname not in result["memory_dirs"]

    def test_full_config_creates_feature_memory(self, full_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(full_config, out)
        for dirname in FEATURE_MEMORY_DIRS.values():
            assert (out / "memory" / dirname).is_dir()
            assert dirname in result["memory_dirs"]

    def test_partial_config_selective_memory(self, partial_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(partial_config, out)
        assert "sprints" in result["memory_dirs"]
        assert "decisions" in result["memory_dirs"]
        assert "signals" not in result["memory_dirs"]
        assert "competitors" not in result["memory_dirs"]

    def test_deploys_core_skills(self, minimal_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(minimal_config, out)
        for skill in CORE_SKILLS:
            skill_dir = out / "skills" / skill
            assert skill_dir.is_dir() or skill not in result["skills"], f"Missing skill {skill}"

    def test_full_config_deploys_feature_skills(self, full_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(full_config, out)
        for flag, skill_name in FEATURE_SKILLS.items():
            assert skill_name in result["skills"], f"Missing feature skill {skill_name}"
            assert (out / "skills" / skill_name / "SKILL.md").exists()

    def test_minimal_config_no_feature_skills(self, minimal_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(minimal_config, out)
        for skill_name in FEATURE_SKILLS.values():
            assert skill_name not in result["skills"]

    def test_result_summary_structure(self, full_config, tmp_path):
        out = tmp_path / "workspace"
        result = generate_workspace(full_config, out)
        assert "files" in result
        assert "skills" in result
        assert "memory_dirs" in result
        assert isinstance(result["files"], list)
        assert isinstance(result["skills"], list)
        assert isinstance(result["memory_dirs"], list)

    def test_idempotent_generation(self, full_config, tmp_path):
        out = tmp_path / "workspace"
        r1 = generate_workspace(full_config, out)
        r2 = generate_workspace(full_config, out)
        assert r1["files"] == r2["files"]
        assert sorted(r1["skills"]) == sorted(r2["skills"])

    def test_user_content_in_generated_files(self, full_config, tmp_path):
        out = tmp_path / "workspace"
        generate_workspace(full_config, out)
        user_md = (out / "USER.md").read_text()
        assert "Athul Rajeev" in user_md
        assert "Example Corp" in user_md

    def test_feature_content_in_agents(self, full_config, tmp_path):
        out = tmp_path / "workspace"
        generate_workspace(full_config, out)
        agents = (out / "AGENTS.md").read_text()
        assert "Sprint Tracking" in agents
        assert "AI Employee" in agents or "XBert" in agents
