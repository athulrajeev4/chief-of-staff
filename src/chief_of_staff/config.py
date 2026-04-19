"""Config loader — reads chief-of-staff.yaml and exposes typed accessors.

Search order:
1. CHIEF_OF_STAFF_CONFIG env var (explicit path)
2. ./chief-of-staff.yaml (project root)
3. ~/.chief-of-staff/config.yaml (global install)

Feature flags default to False when omitted.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class UserConfig:
    name: str
    role: str = ""
    company: str = ""
    timezone: str = "UTC"


@dataclass
class FeaturesConfig:
    sprint_tracking: bool = False
    customer_feedback: bool = False
    competitive_intel: bool = False
    confluence: bool = False
    roadmap_jpd: bool = False
    decision_log: bool = False


@dataclass
class FeedbackIssueType:
    name: str
    label: str = ""
    signal_type: str = "support"


@dataclass
class CustomerFeedbackConfig:
    issue_types: list[FeedbackIssueType] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)


@dataclass
class JiraConfig:
    projects: list[str] = field(default_factory=list)
    team_field: str = ""
    teams: list[str] = field(default_factory=list)
    blocker_statuses: list[str] = field(default_factory=lambda: ["Blocked"])
    customer_feedback: CustomerFeedbackConfig = field(
        default_factory=CustomerFeedbackConfig
    )


@dataclass
class ConfluenceConfig:
    spaces: list[str] = field(default_factory=list)
    labels: dict[str, str] = field(default_factory=dict)


@dataclass
class JPDConfig:
    project: str = ""
    fields: dict[str, str] = field(default_factory=dict)


@dataclass
class CompetitorConfig:
    name: str
    segments: list[str] = field(default_factory=list)
    urls: dict[str, str] = field(default_factory=dict)


@dataclass
class IntegrationsConfig:
    meetings: str = "granola"
    tickets: str = "jira"
    docs: str = "confluence"
    messaging: str = "telegram"


@dataclass
class DeliveryConfig:
    morning_brief: str = "07:00"
    sprint_update: str = "08:30"
    customer_digest: str = "monday 08:00"
    competitive_scan: str = "daily 09:00"


@dataclass
class Config:
    user: UserConfig
    features: FeaturesConfig = field(default_factory=FeaturesConfig)
    integrations: IntegrationsConfig = field(default_factory=IntegrationsConfig)
    jira: JiraConfig = field(default_factory=JiraConfig)
    confluence: ConfluenceConfig = field(default_factory=ConfluenceConfig)
    jpd: JPDConfig = field(default_factory=JPDConfig)
    competitors: list[CompetitorConfig] = field(default_factory=list)
    delivery: DeliveryConfig = field(default_factory=DeliveryConfig)

    _source_path: Path | None = field(default=None, repr=False)


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _parse_user(raw: dict[str, Any]) -> UserConfig:
    if not raw.get("name"):
        raise ConfigError("user.name is required")
    return UserConfig(
        name=raw["name"],
        role=raw.get("role", ""),
        company=raw.get("company", ""),
        timezone=raw.get("timezone", "UTC"),
    )


def _parse_features(raw: dict[str, Any] | None) -> FeaturesConfig:
    if not raw:
        return FeaturesConfig()
    return FeaturesConfig(
        sprint_tracking=bool(raw.get("sprint_tracking", False)),
        customer_feedback=bool(raw.get("customer_feedback", False)),
        competitive_intel=bool(raw.get("competitive_intel", False)),
        confluence=bool(raw.get("confluence", False)),
        roadmap_jpd=bool(raw.get("roadmap_jpd", False)),
        decision_log=bool(raw.get("decision_log", False)),
    )


def _parse_customer_feedback(raw: dict[str, Any] | None) -> CustomerFeedbackConfig:
    if not raw:
        return CustomerFeedbackConfig()
    issue_types = [
        FeedbackIssueType(
            name=it["name"],
            label=it.get("label", ""),
            signal_type=it.get("signal_type", "support"),
        )
        for it in raw.get("issue_types", [])
        if isinstance(it, dict) and "name" in it
    ]
    return CustomerFeedbackConfig(
        issue_types=issue_types,
        projects=raw.get("projects", []),
    )


def _parse_jira(raw: dict[str, Any] | None) -> JiraConfig:
    if not raw:
        return JiraConfig()
    return JiraConfig(
        projects=raw.get("projects", []),
        team_field=raw.get("team_field", ""),
        teams=raw.get("teams", []),
        blocker_statuses=raw.get("blocker_statuses", ["Blocked"]),
        customer_feedback=_parse_customer_feedback(raw.get("customer_feedback")),
    )


def _parse_confluence(raw: dict[str, Any] | None) -> ConfluenceConfig:
    if not raw:
        return ConfluenceConfig()
    return ConfluenceConfig(
        spaces=raw.get("spaces", []),
        labels=raw.get("labels", {}),
    )


def _parse_jpd(raw: dict[str, Any] | None) -> JPDConfig:
    if not raw:
        return JPDConfig()
    return JPDConfig(
        project=raw.get("project", ""),
        fields=raw.get("fields", {}),
    )


def _parse_competitors(raw: list[dict[str, Any]] | None) -> list[CompetitorConfig]:
    if not raw:
        return []
    return [
        CompetitorConfig(
            name=c["name"],
            segments=c.get("segments", []),
            urls=c.get("urls", {}),
        )
        for c in raw
        if isinstance(c, dict) and "name" in c
    ]


def _parse_integrations(raw: dict[str, Any] | None) -> IntegrationsConfig:
    if not raw:
        return IntegrationsConfig()
    return IntegrationsConfig(
        meetings=raw.get("meetings", "granola"),
        tickets=raw.get("tickets", "jira"),
        docs=raw.get("docs", "confluence"),
        messaging=raw.get("messaging", "telegram"),
    )


def _parse_delivery(raw: dict[str, Any] | None) -> DeliveryConfig:
    if not raw:
        return DeliveryConfig()
    return DeliveryConfig(
        morning_brief=raw.get("morning_brief", "07:00"),
        sprint_update=raw.get("sprint_update", "08:30"),
        customer_digest=raw.get("customer_digest", "monday 08:00"),
        competitive_scan=raw.get("competitive_scan", "daily 09:00"),
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class ConfigError(Exception):
    """Raised when config is invalid or missing required fields."""


def parse_config(raw: dict[str, Any], source_path: Path | None = None) -> Config:
    """Parse a raw YAML dict into a validated Config object."""
    if not isinstance(raw, dict):
        raise ConfigError("Config must be a YAML mapping")
    if "user" not in raw:
        raise ConfigError("'user' section is required")

    return Config(
        user=_parse_user(raw["user"]),
        features=_parse_features(raw.get("features")),
        integrations=_parse_integrations(raw.get("integrations")),
        jira=_parse_jira(raw.get("jira")),
        confluence=_parse_confluence(raw.get("confluence")),
        jpd=_parse_jpd(raw.get("jpd")),
        competitors=_parse_competitors(raw.get("competitors")),
        delivery=_parse_delivery(raw.get("delivery")),
        _source_path=source_path,
    )


CONFIG_FILENAMES = [
    "chief-of-staff.yaml",
    "chief-of-staff.yml",
]


def find_config_path() -> Path | None:
    """Locate the config file using the search order."""
    env_path = os.environ.get("CHIEF_OF_STAFF_CONFIG")
    if env_path:
        p = Path(env_path)
        if p.is_file():
            return p
        return None

    for name in CONFIG_FILENAMES:
        p = Path.cwd() / name
        if p.is_file():
            return p

    home_dir = Path.home() / ".chief-of-staff"
    for name in ["config.yaml", "config.yml"]:
        p = home_dir / name
        if p.is_file():
            return p

    return None


def load_config(path: Path | None = None) -> Config:
    """Load and parse config from a file.

    If *path* is None, searches the standard locations.
    Raises ConfigError if no config is found or it is invalid.
    """
    if path is None:
        path = find_config_path()
    if path is None:
        raise ConfigError(
            "No config file found. Run 'chief-of-staff init' to create one, "
            "or set CHIEF_OF_STAFF_CONFIG to the path."
        )

    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")

    try:
        raw = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML in {path}: {exc}") from exc

    return parse_config(raw, source_path=path)


def load_config_optional() -> Config | None:
    """Try to load config; return None if no config file exists.

    Use this for commands that can work without config (parse-vtt, etc.).
    """
    try:
        return load_config()
    except ConfigError:
        return None
