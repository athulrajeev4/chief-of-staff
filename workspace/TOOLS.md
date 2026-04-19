# Tools

## chief-of-staff CLI

Python CLI for deterministic operations. Installed at `~/bin/chief-of-staff`.

Commands:
- `chief-of-staff fetch-transcripts -o <dir>` -- Fetch Teams transcripts from OneDrive
- `chief-of-staff fetch-jira -p <PROJECT>` -- Fetch Jira tickets for a project
- `chief-of-staff fetch-jira --jql "<query>"` -- Fetch with raw JQL
- `chief-of-staff fetch-jira --blockers` -- Fetch blocked tickets only
- `chief-of-staff parse-vtt <file>` -- Clean a VTT transcript file
- `chief-of-staff task-sweep <follow-ups.md> --days N` -- Scan follow-ups for overdue items
- `chief-of-staff webhook-parse < payload.json` -- Parse Jira webhook payload from stdin

## Memory Search

Use `memory_search` for semantic queries across the full notebook.
Use `memory_get` to read specific files or line ranges.

## Browser

Available for kaizen research. Can browse ClawHub, OpenClaw community,
and external documentation.
