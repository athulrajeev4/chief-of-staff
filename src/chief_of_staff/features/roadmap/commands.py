"""JPD roadmap CLI commands."""

from __future__ import annotations

import argparse
import json
import os
import sys


def _env(key: str) -> str:
    val = os.environ.get(key)
    if not val:
        print(f"Error: {key} not set.", file=sys.stderr)
        sys.exit(1)
    return val


def cmd_roadmap_ideas(args: argparse.Namespace) -> None:
    from chief_of_staff.core.jira_client import JiraClient
    from chief_of_staff.features.roadmap.client import RoadmapClient

    jira = JiraClient(
        base_url=_env("JIRA_BASE_URL"),
        email=_env("JIRA_EMAIL"),
        api_token=_env("JIRA_API_TOKEN"),
    )
    roadmap = RoadmapClient(
        jira=jira,
        project=args._config.jpd.project,
        custom_fields=args._config.jpd.fields,
    )

    ideas = roadmap.fetch_ideas(
        status=args.status,
        changed_since_days=args.changed_since,
    )
    summary = roadmap.summarize(ideas)
    print(json.dumps(summary, indent=2, default=str))


def register_commands(sub: argparse._SubParsersAction, config) -> None:
    p = sub.add_parser("roadmap-ideas", help="List JPD roadmap ideas")
    p.add_argument("--status", help="Filter by idea status")
    p.add_argument("--changed-since", type=int, help="Only ideas updated in last N days")
    p.set_defaults(func=cmd_roadmap_ideas, _config=config)
