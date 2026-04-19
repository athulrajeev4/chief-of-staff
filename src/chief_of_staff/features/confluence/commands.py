"""Confluence CLI commands."""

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


def _make_client():
    from chief_of_staff.features.confluence.client import ConfluenceClient
    return ConfluenceClient(
        base_url=_env("JIRA_BASE_URL"),
        email=_env("JIRA_EMAIL"),
        api_token=_env("JIRA_API_TOKEN"),
    )


def cmd_confluence_search(args: argparse.Namespace) -> None:
    client = _make_client()

    if args.query:
        results = client.search(args.query, limit=args.limit)
    elif args.space and args.label:
        results = client.list_pages_in_space(args.space, label=args.label, limit=args.limit)
    elif args.space and args.modified_since:
        results = client.get_recently_modified(args.space, days=args.modified_since, limit=args.limit)
    elif args.space:
        results = client.list_pages_in_space(args.space, limit=args.limit)
    elif args.label:
        results = client.get_pages_by_label(args.label, limit=args.limit)
    else:
        print("Error: provide --query, --space, or --label", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(results, indent=2))


def cmd_confluence_page(args: argparse.Namespace) -> None:
    client = _make_client()
    page = client.get_page(args.id)
    print(json.dumps(page, indent=2))


def register_commands(sub: argparse._SubParsersAction, config) -> None:
    p_search = sub.add_parser("confluence-search", help="Search Confluence pages")
    p_search.add_argument("--query", help="CQL query string")
    p_search.add_argument("--space", help="Confluence space key")
    p_search.add_argument("--label", help="Filter by label")
    p_search.add_argument("--modified-since", type=int, help="Pages modified in last N days")
    p_search.add_argument("--limit", type=int, default=25, help="Max results")
    p_search.set_defaults(func=cmd_confluence_search, _config=config)

    p_page = sub.add_parser("confluence-page", help="Fetch a Confluence page by ID")
    p_page.add_argument("--id", required=True, help="Page ID")
    p_page.set_defaults(func=cmd_confluence_page, _config=config)
