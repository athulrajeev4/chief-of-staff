"""Customer feedback CLI commands."""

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


def cmd_feedback_summary(args: argparse.Namespace) -> None:
    from chief_of_staff.core.jira_client import JiraClient
    from chief_of_staff.features.feedback.client import FeedbackClient

    jira = JiraClient(
        base_url=_env("JIRA_BASE_URL"),
        email=_env("JIRA_EMAIL"),
        api_token=_env("JIRA_API_TOKEN"),
    )
    fb = FeedbackClient(jira=jira)

    all_types = [
        {"name": it.name, "label": it.label, "signal_type": it.signal_type}
        for it in args._config.jira.customer_feedback.issue_types
    ]
    if args.type:
        filter_names = {t.upper() for t in args.type}
        issue_types = [it for it in all_types if it["name"].upper() in filter_names]
    else:
        issue_types = all_types
    projects = args._config.jira.customer_feedback.projects

    tickets = fb.fetch_feedback(issue_types, projects, days=args.days)
    grouped = fb.group_by_signal_type(tickets)

    result = {
        "total_tickets": len(tickets),
        "days": args.days,
        "by_signal_type": {
            st: {"count": len(tix), "tickets": tix}
            for st, tix in grouped.items()
        },
    }
    print(json.dumps(result, indent=2, default=str))


def register_commands(sub: argparse._SubParsersAction, config) -> None:
    p = sub.add_parser("feedback-summary", help="Customer feedback digest")
    p.add_argument("--days", type=int, default=7, help="Lookback window in days")
    p.add_argument("--type", action="append", help="Filter to specific issue type (e.g. --type SUPPORT --type FEEDBACK)")
    p.set_defaults(func=cmd_feedback_summary, _config=config)
