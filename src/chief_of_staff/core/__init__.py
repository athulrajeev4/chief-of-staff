"""Core modules — always-loaded deterministic plumbing.

Re-exports all public symbols for backward compatibility so that
``from chief_of_staff.granola_client import GranolaClient`` still works
via the re-export stubs in the parent package.
"""

from chief_of_staff.core.granola_client import GranolaClient
from chief_of_staff.core.jira_client import JiraClient
from chief_of_staff.core.vtt_parser import parse_vtt
from chief_of_staff.core.task_sweep import (
    parse_follow_ups,
    find_overdue,
    find_due_within,
    detect_patterns,
)
from chief_of_staff.core.jira_webhook import parse_webhook
from chief_of_staff.core.local_transcripts import (
    ensure_inbox,
    list_new_files,
    ingest_file,
    mark_processed,
)

__all__ = [
    "GranolaClient",
    "JiraClient",
    "parse_vtt",
    "parse_follow_ups",
    "find_overdue",
    "find_due_within",
    "detect_patterns",
    "parse_webhook",
    "ensure_inbox",
    "list_new_files",
    "ingest_file",
    "mark_processed",
]
