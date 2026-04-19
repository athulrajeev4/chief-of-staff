"""Competitive intelligence CLI commands."""

from __future__ import annotations

import argparse
import json
import sys


def cmd_competitive_scan(args: argparse.Namespace) -> None:
    from chief_of_staff.features.competitive.monitor import CompetitiveMonitor

    monitor = CompetitiveMonitor(args._config.competitors)

    if args.list:
        result = monitor.list_competitors()
    elif args.competitor:
        comp = monitor.get_competitor(args.competitor)
        if not comp:
            print(f"Competitor '{args.competitor}' not found in config.", file=sys.stderr)
            sys.exit(1)
        result = monitor.scan_summary(args.competitor)
    else:
        result = monitor.scan_summary()

    print(json.dumps(result, indent=2, default=str))


def register_commands(sub: argparse._SubParsersAction, config) -> None:
    p = sub.add_parser("competitive-scan", help="Scan competitor sources")
    p.add_argument("--competitor", help="Scan a specific competitor")
    p.add_argument("--list", action="store_true", help="List all configured competitors")
    p.set_defaults(func=cmd_competitive_scan, _config=config)
