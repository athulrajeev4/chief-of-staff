# Tools

## chief-of-staff CLI

Python CLI for deterministic operations. Installed at `~/bin/chief-of-staff`.

Commands:
- `chief-of-staff fetch-meetings --hours N` -- Fetch Granola meetings from the last N hours
- `chief-of-staff fetch-meetings --after YYYY-MM-DD` -- Fetch meetings after a date
- `chief-of-staff fetch-meetings --before YYYY-MM-DD` -- Fetch meetings before a date
- `chief-of-staff fetch-meetings --note-id not_xxxx` -- Fetch a specific note by ID
- `chief-of-staff fetch-meetings --note-id not_xxxx --transcript` -- Fetch with full transcript
- `chief-of-staff inbox` -- Check ~/chief-of-staff-inbox/ for new local meeting notes
- `chief-of-staff fetch-jira -p <PROJECT>` -- Fetch Jira tickets for a project
- `chief-of-staff fetch-jira --jql "<query>"` -- Fetch with raw JQL
- `chief-of-staff fetch-jira --blockers` -- Fetch blocked tickets only
- `chief-of-staff parse-vtt <file>` -- Clean a VTT transcript file
- `chief-of-staff task-sweep <follow-ups.md> --days N` -- Scan follow-ups for overdue items
- `echo '{}' | chief-of-staff webhook-parse` -- Parse Jira webhook payload from stdin

## Memory Search

Use `memory_search` for semantic queries across the full notebook.
Use `memory_get` to read specific files or line ranges.

## Browser

Available for kaizen research. Can browse ClawHub, OpenClaw community,
and external documentation.
