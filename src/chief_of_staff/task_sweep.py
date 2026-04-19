"""Backward-compatibility re-export — real module is at core/task_sweep.py."""
from chief_of_staff.core.task_sweep import *  # noqa: F401,F403
from chief_of_staff.core.task_sweep import (  # noqa: F811
    parse_follow_ups,
    find_overdue,
    find_due_within,
    detect_patterns,
)
