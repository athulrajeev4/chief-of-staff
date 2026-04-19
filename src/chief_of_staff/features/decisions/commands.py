"""Decision log CLI commands."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


DEFAULT_MEMORY_DIR = Path.home() / ".openclaw" / "workspace" / "memory"


def cmd_decisions(args: argparse.Namespace) -> None:
    from chief_of_staff.features.decisions.store import DecisionStore

    memory_dir = Path(args.memory_dir) if args.memory_dir else DEFAULT_MEMORY_DIR
    store = DecisionStore(memory_dir)

    if args.search:
        decisions = store.search(args.search, days=args.days)
    else:
        decisions = store.list_decisions(days=args.days)

    result = {
        "total": len(decisions),
        "days_filter": args.days,
        "search": args.search,
        "decisions": decisions,
    }
    print(json.dumps(result, indent=2, default=str))


def register_commands(sub: argparse._SubParsersAction, config) -> None:
    p = sub.add_parser("decisions", help="Show recent decisions from the log")
    p.add_argument("--days", type=int, help="Filter to decisions from the last N days")
    p.add_argument("--search", help="Search decisions by keyword")
    p.add_argument("--memory-dir", help="Override memory directory path")
    p.set_defaults(func=cmd_decisions, _config=config)
