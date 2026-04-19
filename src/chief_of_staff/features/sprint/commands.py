"""Sprint tracking CLI commands."""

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


def cmd_sprint_status(args: argparse.Namespace) -> None:
    from chief_of_staff.core.jira_client import JiraClient
    from chief_of_staff.features.sprint.client import SprintClient

    jira = JiraClient(
        base_url=_env("JIRA_BASE_URL"),
        email=_env("JIRA_EMAIL"),
        api_token=_env("JIRA_API_TOKEN"),
    )
    sprint = SprintClient(
        jira=jira,
        team_field=args._config.jira.team_field,
        blocker_statuses=args._config.jira.blocker_statuses,
    )

    tickets = sprint.fetch_sprint_status(
        teams=args._config.jira.teams,
        team=args.team,
    )
    summary = sprint.summarize(tickets, args._config.jira.teams)

    if args.format == "summary":
        for team_name, team_data in summary["teams"].items():
            total = team_data["total"]
            done = team_data["done"]
            at_risk = team_data["at_risk"]
            pct = team_data["completion_pct"]
            print(f"{team_name}: {done}/{total} done ({pct}%), {at_risk} at risk")
    else:
        print(json.dumps(summary, indent=2, default=str))


def register_commands(sub: argparse._SubParsersAction, config) -> None:
    p = sub.add_parser("sprint-status", help="Sprint health for configured teams")
    p.add_argument("--team", help="Filter to a specific team")
    p.add_argument("--format", choices=["json", "summary"], default="json", help="Output format")
    p.set_defaults(func=cmd_sprint_status, _config=config)
