"""Tests for init and deploy CLI commands."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from chief_of_staff.cli import cmd_deploy, cmd_init


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

MINIMAL_YAML = {
    "user": {"name": "Test User", "role": "PM", "company": "Acme", "timezone": "UTC"},
    "features": {"sprint_tracking": False, "customer_feedback": False},
}

FULL_YAML = {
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
    "integrations": {"meetings": "granola", "tickets": "jira"},
    "jira": {
        "projects": ["PROJ"],
        "teams": ["AI Employee"],
        "customer_feedback": {
            "issue_types": [
                {"name": "SUPPORT", "label": "Early Adopter Support", "signal_type": "support"},
            ],
        },
    },
    "confluence": {"spaces": ["AI"]},
    "jpd": {"project": "JPD"},
    "competitors": [{"name": "Intercom", "segments": ["AI Support"], "urls": {}}],
}


def _write_config(tmp_path: Path, raw: dict = MINIMAL_YAML) -> Path:
    p = tmp_path / "chief-of-staff.yaml"
    p.write_text(yaml.dump(raw, default_flow_style=False))
    return p


class FakeArgs:
    """Mimics argparse.Namespace with sensible defaults."""

    dry_run = False

    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


# ---------------------------------------------------------------------------
# Deploy command
# ---------------------------------------------------------------------------

class TestDeploy:
    def test_deploy_minimal(self, tmp_path):
        cfg_file = _write_config(tmp_path)
        out_dir = tmp_path / "workspace"
        args = FakeArgs(config=str(cfg_file), output=str(out_dir))
        cmd_deploy(args)

        assert (out_dir / "AGENTS.md").exists()
        assert (out_dir / "TOOLS.md").exists()
        assert (out_dir / "BOOT.md").exists()
        assert (out_dir / "HEARTBEAT.md").exists()
        assert (out_dir / "openclaw.json").exists()
        assert (out_dir / "memory" / "follow-ups.md").exists()

    def test_deploy_full(self, tmp_path):
        cfg_file = _write_config(tmp_path, FULL_YAML)
        out_dir = tmp_path / "workspace"
        args = FakeArgs(config=str(cfg_file), output=str(out_dir))
        cmd_deploy(args)

        agents = (out_dir / "AGENTS.md").read_text()
        assert "Sprint Tracking" in agents
        assert "Customer Feedback" in agents
        assert "Competitive Intelligence" in agents

        assert (out_dir / "memory" / "sprints").is_dir()
        assert (out_dir / "memory" / "signals").is_dir()
        assert (out_dir / "memory" / "competitors").is_dir()
        assert (out_dir / "memory" / "roadmap").is_dir()
        assert (out_dir / "memory" / "decisions").is_dir()

    def test_deploy_user_content(self, tmp_path):
        cfg_file = _write_config(tmp_path, FULL_YAML)
        out_dir = tmp_path / "workspace"
        args = FakeArgs(config=str(cfg_file), output=str(out_dir))
        cmd_deploy(args)

        user_md = (out_dir / "USER.md").read_text()
        assert "Athul Rajeev" in user_md
        assert "Example Corp" in user_md

    def test_deploy_dry_run(self, tmp_path, capsys):
        cfg_file = _write_config(tmp_path)
        out_dir = tmp_path / "workspace"
        args = FakeArgs(config=str(cfg_file), output=str(out_dir), dry_run=True)
        cmd_deploy(args)
        assert not out_dir.exists()
        captured = capsys.readouterr()
        assert "Dry run" in captured.out
        assert "AGENTS.md" in captured.out

    def test_deploy_no_config_exits(self, tmp_path):
        out_dir = tmp_path / "workspace"
        args = FakeArgs(config=str(tmp_path / "nonexistent.yaml"), output=str(out_dir))
        with pytest.raises(SystemExit):
            cmd_deploy(args)

    def test_deploy_default_output(self, tmp_path, monkeypatch):
        cfg_file = _write_config(tmp_path)
        default_out = tmp_path / ".openclaw" / "workspace"
        monkeypatch.setattr("chief_of_staff.cli.DEFAULT_DEPLOY_DIR", default_out)
        args = FakeArgs(config=str(cfg_file), output=None)
        cmd_deploy(args)
        assert (default_out / "AGENTS.md").exists()

    def test_deploy_idempotent(self, tmp_path):
        cfg_file = _write_config(tmp_path, FULL_YAML)
        out_dir = tmp_path / "workspace"
        args = FakeArgs(config=str(cfg_file), output=str(out_dir))
        cmd_deploy(args)
        cmd_deploy(args)
        assert (out_dir / "AGENTS.md").exists()

    def test_deploy_creates_skill_dirs(self, tmp_path):
        cfg_file = _write_config(tmp_path, FULL_YAML)
        out_dir = tmp_path / "workspace"
        args = FakeArgs(config=str(cfg_file), output=str(out_dir))
        cmd_deploy(args)
        skills_dir = out_dir / "skills"
        assert skills_dir.is_dir()

    def test_deploy_openclaw_json_valid(self, tmp_path):
        cfg_file = _write_config(tmp_path)
        out_dir = tmp_path / "workspace"
        args = FakeArgs(config=str(cfg_file), output=str(out_dir))
        cmd_deploy(args)
        content = (out_dir / "openclaw.json").read_text()
        parsed = json.loads(content)
        assert "agents" in parsed
        assert "skills" in parsed


# ---------------------------------------------------------------------------
# Init command
# ---------------------------------------------------------------------------

class TestInit:
    def test_init_creates_config(self, tmp_path, monkeypatch):
        monkeypatch.setattr("chief_of_staff.cli.DEFAULT_DEPLOY_DIR", tmp_path / "deploy")
        inputs = iter([
            "Jane PM",          # name
            "PM",               # role
            "Acme",             # company
            "US/Pacific",       # timezone
            "y",                # sprint_tracking
            "n",                # customer_feedback
            "n",                # competitive_intel
            "n",                # confluence
            "n",                # roadmap_jpd
            "n",                # decision_log
            "n",                # deploy now?
        ])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))
        target = tmp_path / "chief-of-staff.yaml"
        args = FakeArgs(output=str(target), force=False)
        cmd_init(args)

        assert target.exists()
        loaded = yaml.safe_load(target.read_text())
        assert loaded["user"]["name"] == "Jane PM"
        assert loaded["user"]["company"] == "Acme"
        assert loaded["features"]["sprint_tracking"] is True
        assert loaded["features"]["customer_feedback"] is False

    def test_init_refuses_overwrite(self, tmp_path, monkeypatch):
        target = tmp_path / "chief-of-staff.yaml"
        target.write_text("existing: true")
        args = FakeArgs(output=str(target), force=False)
        with pytest.raises(SystemExit):
            cmd_init(args)

    def test_init_force_overwrites(self, tmp_path, monkeypatch):
        monkeypatch.setattr("chief_of_staff.cli.DEFAULT_DEPLOY_DIR", tmp_path / "deploy")
        target = tmp_path / "chief-of-staff.yaml"
        target.write_text("existing: true")
        inputs = iter([
            "Bob", "", "Corp", "", "n", "n", "n", "n", "n", "n", "n",
        ])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))
        args = FakeArgs(output=str(target), force=True)
        cmd_init(args)

        loaded = yaml.safe_load(target.read_text())
        assert loaded["user"]["name"] == "Bob"

    def test_init_deploys_when_confirmed(self, tmp_path, monkeypatch):
        deploy_dir = tmp_path / "deploy"
        monkeypatch.setattr("chief_of_staff.cli.DEFAULT_DEPLOY_DIR", deploy_dir)
        inputs = iter([
            "Alice", "Engineer", "StartupCo", "UTC",
            "n", "n", "n", "n", "n", "n",
            "y",  # deploy now
        ])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))
        target = tmp_path / "chief-of-staff.yaml"
        args = FakeArgs(output=str(target), force=False)
        cmd_init(args)

        assert (deploy_dir / "AGENTS.md").exists()
        assert (deploy_dir / "USER.md").exists()

    def test_init_empty_name_exits(self, tmp_path, monkeypatch):
        inputs = iter([""])
        monkeypatch.setattr("builtins.input", lambda _: next(inputs))
        target = tmp_path / "chief-of-staff.yaml"
        args = FakeArgs(output=str(target), force=False)
        with pytest.raises(SystemExit):
            cmd_init(args)
