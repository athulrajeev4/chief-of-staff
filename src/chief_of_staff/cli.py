"""CLI entry point — thin loader with plugin discovery.

Core commands are always registered. Feature commands are loaded
dynamically based on the feature flags in chief-of-staff.yaml.
"""

from __future__ import annotations

import argparse
import datetime
import importlib
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from chief_of_staff.config import load_config, load_config_optional, ConfigError

# Maps feature flag name -> Python module path containing register_commands()
FEATURE_MODULES: dict[str, str] = {
    "sprint_tracking": "chief_of_staff.features.sprint",
    "customer_feedback": "chief_of_staff.features.feedback",
    "competitive_intel": "chief_of_staff.features.competitive",
    "confluence": "chief_of_staff.features.confluence",
    "roadmap_jpd": "chief_of_staff.features.roadmap",
    "decision_log": "chief_of_staff.features.decisions",
}


def _env(key: str) -> str:
    val = os.environ.get(key)
    if not val:
        print(f"Error: {key} not set. Copy .env.example to .env and fill it in.", file=sys.stderr)
        sys.exit(1)
    return val


# ---------------------------------------------------------------------------
# Core command handlers
# ---------------------------------------------------------------------------

def cmd_fetch_jira(args: argparse.Namespace) -> None:
    from chief_of_staff.core.jira_client import JiraClient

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
    from chief_of_staff.core.vtt_parser import parse_vtt

    path = Path(args.file)
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)
    print(parse_vtt(path.read_text()))


def cmd_task_sweep(args: argparse.Namespace) -> None:
    from chief_of_staff.core.task_sweep import (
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
    from chief_of_staff.core.granola_client import GranolaClient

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
    from chief_of_staff.core.local_transcripts import list_new_files, ingest_file, ensure_inbox
    from chief_of_staff.core.vtt_parser import parse_vtt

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
    from chief_of_staff.core.jira_webhook import parse_webhook

    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print("Error: invalid JSON on stdin", file=sys.stderr)
        sys.exit(1)
    result = parse_webhook(payload)
    print(json.dumps(result, indent=2, default=str))


# ---------------------------------------------------------------------------
# Meta command handlers — init, deploy
# ---------------------------------------------------------------------------

DEFAULT_DEPLOY_DIR = Path.home() / ".openclaw" / "workspace"


def cmd_deploy(args: argparse.Namespace) -> None:
    from chief_of_staff.generator import generate_workspace, render_template, WORKSPACE_TEMPLATES

    config_path = getattr(args, "config", None)
    config_path = Path(config_path) if config_path else None

    try:
        cfg = load_config(config_path)
    except ConfigError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    output = Path(args.output) if args.output else DEFAULT_DEPLOY_DIR

    if args.dry_run:
        print("Dry run — would generate the following files:\n")
        for tmpl in WORKSPACE_TEMPLATES:
            out_name = tmpl.removesuffix(".j2")
            content = render_template(tmpl, cfg)
            print(f"--- {out_name} ({len(content)} chars) ---")
        print("\nNo files written.")
        return

    result = generate_workspace(cfg, output)

    print(f"Deployed to {output}")
    print(f"  Files:      {', '.join(result['files'])}")
    print(f"  Skills:     {', '.join(result['skills'])}")
    print(f"  Memory:     {', '.join(result['memory_dirs'])}")


def cmd_init(args: argparse.Namespace) -> None:
    import yaml
    from chief_of_staff.generator import generate_workspace

    target = Path(args.output) if args.output else Path.cwd() / "chief-of-staff.yaml"

    if target.exists() and not args.force:
        print(f"Config already exists at {target}. Use --force to overwrite.", file=sys.stderr)
        sys.exit(1)

    print("Chief of Staff — Setup Wizard\n")
    name = input("Your name: ").strip()
    if not name:
        print("Name is required.", file=sys.stderr)
        sys.exit(1)

    role = input("Your role [Product Manager]: ").strip() or "Product Manager"
    company = input("Company name: ").strip()
    timezone = input("Timezone [UTC]: ").strip() or "UTC"

    print("\nFeature flags (y/n):")
    features: dict[str, bool] = {}
    feature_prompts = [
        ("sprint_tracking", "Sprint tracking (daily sprint health)"),
        ("customer_feedback", "Customer feedback analysis (support ticket themes)"),
        ("competitive_intel", "Competitive intelligence (monitor competitors)"),
        ("confluence", "Confluence integration (read PRDs and docs)"),
        ("roadmap_jpd", "JPD roadmap tracking (Jira Product Discovery)"),
        ("decision_log", "Decision log (scan meetings for decisions)"),
    ]
    for key, prompt in feature_prompts:
        answer = input(f"  {prompt}? [y/N] ").strip().lower()
        features[key] = answer in ("y", "yes")

    raw_config: dict = {
        "user": {
            "name": name,
            "role": role,
            "company": company,
            "timezone": timezone,
        },
        "features": features,
        "integrations": {
            "meetings": "granola",
            "tickets": "jira",
            "docs": "confluence",
            "messaging": "telegram",
        },
        "jira": {
            "projects": [],
            "team_field": "",
            "teams": [],
        },
        "delivery": {
            "morning_brief": "07:00",
            "sprint_update": "08:30",
            "customer_digest": "monday 08:00",
            "competitive_scan": "daily 09:00",
        },
    }

    if target.suffix not in (".yaml", ".yml"):
        target = target / "chief-of-staff.yaml"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(yaml.dump(raw_config, default_flow_style=False, sort_keys=False))
    print(f"\nConfig written to {target}")

    deploy = input("Deploy workspace now? [Y/n] ").strip().lower()
    if deploy not in ("n", "no"):
        cfg = load_config(target)
        out = DEFAULT_DEPLOY_DIR
        result = generate_workspace(cfg, out)
        print(f"Deployed to {out}")
        print(f"  Files:  {', '.join(result['files'])}")
        print(f"  Skills: {', '.join(result['skills'])}")


# ---------------------------------------------------------------------------
# Command registration
# ---------------------------------------------------------------------------

def _register_core_commands(sub: argparse._SubParsersAction) -> None:
    """Register commands that are always available."""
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


def cmd_discover_fields(args: argparse.Namespace) -> None:
    """Query Jira REST API to discover custom field IDs and project keys."""
    import requests as _requests
    from requests.auth import HTTPBasicAuth

    base = _env("JIRA_BASE_URL")
    auth = HTTPBasicAuth(_env("JIRA_EMAIL"), _env("JIRA_API_TOKEN"))

    print("=== Jira Projects ===\n")
    resp = _requests.get(f"{base}/rest/api/3/project", auth=auth, timeout=15)
    resp.raise_for_status()
    projects = resp.json()
    jpd_projects = []
    for p in sorted(projects, key=lambda x: x["key"]):
        ptype = p.get("projectTypeKey", "")
        marker = ""
        if ptype == "product_discovery":
            marker = "  <-- JPD (Product Discovery)"
            jpd_projects.append(p["key"])
        print(f"  {p['key']:12s} {p['name']}{marker}")

    if jpd_projects:
        print(f"\nJPD project(s) found: {', '.join(jpd_projects)}")
    else:
        print("\nNo JPD projects found. Check Jira admin for Product Discovery projects.")

    print("\n=== Custom Fields ===\n")
    resp = _requests.get(f"{base}/rest/api/3/field", auth=auth, timeout=15)
    resp.raise_for_status()
    fields = resp.json()

    custom_fields = [f for f in fields if f.get("custom", False)]
    custom_fields.sort(key=lambda f: f["name"].lower())

    team_matches = []
    scoring_matches = []
    for f in custom_fields:
        name_lower = f["name"].lower()
        fid = f["id"]
        fname = f["name"]

        is_team = "team" in name_lower and "template" not in name_lower
        is_scoring = any(k in name_lower for k in ("impact", "effort", "confidence", "rice", "priority score"))

        marker = ""
        if is_team:
            marker = "  <-- likely Team field"
            team_matches.append(f)
        if is_scoring:
            marker = "  <-- possible scoring field"
            scoring_matches.append(f)

        if args.all or is_team or is_scoring:
            print(f"  {fid:30s} {fname}{marker}")

    if not args.all:
        print(f"\n  ({len(custom_fields)} total custom fields — use --all to see all)")

    print("\n=== Recommendations ===\n")
    if team_matches:
        for f in team_matches:
            print(f"  team_field: \"{f['id']}\"   # {f['name']}")
    else:
        print("  No obvious 'Team' field found. Run with --all and search manually.")

    if scoring_matches:
        for f in scoring_matches:
            print(f"  {f['name'].lower():12s}: \"{f['id']}\"")

    if jpd_projects:
        print(f"\n  jpd.project: \"{jpd_projects[0]}\"")

    print()


def _register_meta_commands(sub: argparse._SubParsersAction) -> None:
    """Register init, deploy, and discover-fields commands."""
    p_deploy = sub.add_parser("deploy", help="Generate and deploy workspace files")
    p_deploy.add_argument("-c", "--config", help="Path to chief-of-staff.yaml")
    p_deploy.add_argument("-o", "--output", help="Output directory (default: ~/.openclaw/workspace/)")
    p_deploy.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    p_deploy.set_defaults(func=cmd_deploy)

    p_init = sub.add_parser("init", help="Interactive setup wizard")
    p_init.add_argument("-o", "--output", help="Config file output path")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing config")
    p_init.set_defaults(func=cmd_init)

    p_discover = sub.add_parser("discover-fields", help="Discover Jira custom field IDs and project keys")
    p_discover.add_argument("--all", action="store_true", help="Show all custom fields, not just likely matches")
    p_discover.set_defaults(func=cmd_discover_fields)


def _register_feature_commands(sub: argparse._SubParsersAction, config) -> None:
    """Discover and register commands from enabled feature plugins."""
    if config is None:
        return

    features = config.features
    for flag_name, module_path in FEATURE_MODULES.items():
        if not getattr(features, flag_name, False):
            continue
        try:
            mod = importlib.import_module(module_path)
        except ImportError:
            continue
        register_fn = getattr(mod, "register_commands", None)
        if register_fn:
            register_fn(sub, config)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent


def main() -> None:
    load_dotenv(PROJECT_DIR / ".env")
    load_dotenv()

    config = load_config_optional()

    parser = argparse.ArgumentParser(
        prog="chief-of-staff",
        description="CLI tools for Chief of Staff — autonomous PM assistant",
    )
    sub = parser.add_subparsers(dest="command")

    _register_core_commands(sub)
    _register_meta_commands(sub)
    _register_feature_commands(sub, config)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
