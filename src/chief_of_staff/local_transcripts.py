"""Backward-compatibility re-export — real module is at core/local_transcripts.py."""
from chief_of_staff.core.local_transcripts import *  # noqa: F401,F403
from chief_of_staff.core.local_transcripts import (  # noqa: F811
    ensure_inbox,
    list_new_files,
    ingest_file,
    mark_processed,
)
