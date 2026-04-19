"""Local transcript ingestion — watch a folder for .vtt or .txt meeting notes."""

from __future__ import annotations

import json
from pathlib import Path

INBOX_DIR = Path.home() / "chief-of-staff-inbox"
PROCESSED_LOG = INBOX_DIR / ".processed.json"


def ensure_inbox() -> Path:
    """Create the inbox folder if it doesn't exist."""
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    return INBOX_DIR


def get_processed() -> set[str]:
    """Return set of already-processed filenames."""
    if PROCESSED_LOG.exists():
        return set(json.loads(PROCESSED_LOG.read_text()))
    return set()


def mark_processed(filename: str) -> None:
    """Mark a file as processed."""
    done = get_processed()
    done.add(filename)
    PROCESSED_LOG.write_text(json.dumps(sorted(done), indent=2))


def list_new_files() -> list[Path]:
    """Return unprocessed .vtt and .txt files in the inbox."""
    ensure_inbox()
    processed = get_processed()
    extensions = {".vtt", ".txt", ".md"}
    files = [
        f for f in sorted(INBOX_DIR.iterdir())
        if f.suffix in extensions
        and f.name not in processed
        and not f.name.startswith(".")
    ]
    return files


def ingest_file(path: Path) -> str:
    """Read and return file content, mark as processed."""
    content = path.read_text()
    mark_processed(path.name)
    return content
