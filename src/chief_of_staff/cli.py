"""CLI entry point — `chief-of-staff` commands for OpenClaw tool integration."""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def _env(key: str) -> str:
    val = os.environ.get(key)
    if not val:
        print(f"Error: {key} not set. Copy .env.example to .env and fill it in.", file=sys.stderr)
        sys.exit(1)
    return val


def cmd_fetch_jira(args: argparse.Namespace) -> None:
    from chief_of_staff.jira_client import JiraClient

    client = JiraClient(
        base_url=_env("JIRA_BASE_URL"),
        email=_env("JIRA_EMAIL"),
        api_token=_env("JIRA_API_TOKEN"),
    )
    tickets = client.fetch_tickets(
        project=args.project,
        jql=args.jql,
        filter_blockers=args.blockers,
    )
    print(json.dumps(tickets, indent=2))


def cmd_parse_vtt(args: argparse.Namespace) -> None:
    from chief_of_staff.vtt_parser import parse_vtt

    path = Path(args.file)
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)
    print(parse_vtt(path.read_text()))


def cmd_task_sweep(args: argparse.Namespace) -> None:
    from chief_of_staff.task_sweep import (
        parse_follow_ups,
        find_overdue,
        find_due_within,
        detect_patterns,
    )

    path = Path(args.file)
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)

    items = parse_follow_ups(path.read_text())
    today = datetime.date.today()

    overdue = find_overdue(items, today=today)
    due_soon = find_due_within(items, days=args.days, today=today)
    patterns = detect_patterns(overdue)

    result = {
        "overdue": [
            {"owner": i["owner"], "task": i["task"], "due": str(i["due"])}
            for i in overdue
        ],
        "due_soon": [
            {"owner": i["owner"], "task": i["task"], "due": str(i["due"])}
            for i in due_soon
        ],
        "repeat_offenders": patterns,
    }
    print(json.dumps(result, indent=2))


def cmd_fetch_meetings(args: argparse.Namespace) -> None:
    from chief_of_staff.granola_client import GranolaClient

    client = GranolaClient(api_key=_env("GRANOLA_API_KEY"))

    if args.note_id:
        note = client.get_note(args.note_id, include_transcript=args.transcript)
        print(json.dumps(note, indent=2))
        return

    if args.hours:
        meetings = client.fetch_recent_meetings(hours=args.hours)
    else:
        kwargs: dict = {}
        if args.after:
            kwargs["created_after"] = args.after
        if args.before:
            kwargs["created_before"] = args.before
        meetings = client.list_all_notes(**kwargs)

    print(json.dumps(meetings, indent=2))


def cmd_inbox(args: argparse.Namespace) -> None:
    from chief_of_staff.local_transcripts import list_new_files, ingest_file, ensure_inbox
    from chief_of_staff.vtt_parser import parse_vtt

    ensure_inbox()
    new_files = list_new_files()
    if not new_files:
        print(json.dumps({"new_files": 0, "inbox": str(ensure_inbox())}))
        return

    results = []
    for f in new_files:
        content = ingest_file(f)
        if f.suffix == ".vtt":
            content = parse_vtt(content)
        results.append({
            "file": f.name,
            "content": content,
        })

    print(json.dumps({"new_files": len(results), "files": results}, indent=2))


def cmd_webhook_parse(args: argparse.Namespace) -> None:
    from chief_of_staff.jira_webhook import parse_webhook

    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print("Error: invalid JSON on stdin", file=sys.stderr)
        sys.exit(1)
    result = parse_webhook(payload)
    print(json.dumps(result, indent=2, default=str))


PROJECT_DIR = Path(__file__).resolve().parent.parent.parent


def main() -> None:
    load_dotenv(PROJECT_DIR / ".env")
    load_dotenv()  # also check cwd as fallback

    parser = argparse.ArgumentParser(
        prog="chief-of-staff",
        description="CLI tools for Chief of Staff OpenClaw agent",
    )
    sub = parser.add_subparsers(dest="command")

    p_meetings = sub.add_parser("fetch-meetings", help="Fetch meetings from Granola")
    p_meetings.add_argument("--hours", type=int, help="Fetch meetings from the last N hours")
    p_meetings.add_argument("--after", help="Created after date (YYYY-MM-DD)")
    p_meetings.add_argument("--before", help="Created before date (YYYY-MM-DD)")
    p_meetings.add_argument("--note-id", help="Fetch a specific note by ID")
    p_meetings.add_argument("--transcript", action="store_true", help="Include transcript")
    p_meetings.set_defaults(func=cmd_fetch_meetings)

    p_jira = sub.add_parser("fetch-jira", help="Fetch Jira tickets as JSON")
    p_jira.add_argument("-p", "--project", help="Jira project key")
    p_jira.add_argument("--jql", help="Raw JQL query")
    p_jira.add_argument("--blockers", action="store_true", help="Only show blocked tickets")
    p_jira.set_defaults(func=cmd_fetch_jira)

    p_vtt = sub.add_parser("parse-vtt", help="Parse a .vtt file to clean text")
    p_vtt.add_argument("file", help="Path to .vtt file")
    p_vtt.set_defaults(func=cmd_parse_vtt)

    p_sweep = sub.add_parser("task-sweep", help="Scan follow-ups for overdue items")
    p_sweep.add_argument("file", help="Path to follow-ups.md")
    p_sweep.add_argument("--days", type=int, default=3, help="Look-ahead window in days")
    p_sweep.set_defaults(func=cmd_task_sweep)

    p_webhook = sub.add_parser("webhook-parse", help="Parse Jira webhook payload from stdin")
    p_webhook.set_defaults(func=cmd_webhook_parse)

    p_inbox = sub.add_parser("inbox", help="Check inbox for new meeting notes")
    p_inbox.set_defaults(func=cmd_inbox)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
