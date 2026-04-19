# Skill: chief-of-staff-fetch

> Wraps the `chief-of-staff` Python CLI for data gathering from Granola, local inbox, and Jira.

## When to Use

Use this skill whenever you need to fetch fresh data from external sources:
- Morning brief needs latest meetings and Jira tickets
- Heartbeat detects a need to check for new meetings or blockers
- User requests a current status check

## Commands

### Fetch Granola Meetings

```bash
chief-of-staff fetch-meetings --hours 24
```

Fetches meetings from the Granola API for the last N hours. Returns JSON with
meeting summaries. For a specific note with full transcript:

```bash
chief-of-staff fetch-meetings --note-id not_xxxx --transcript
```

After fetching, process new meetings with the **meeting-processor** skill.

### Check Local Inbox

```bash
chief-of-staff inbox
```

Checks `~/chief-of-staff-inbox/` for new `.vtt`, `.txt`, or `.md` files not yet
processed. Returns JSON with file contents (VTT files are auto-cleaned).
Use this as a fallback for meetings not captured in Granola (ad-hoc calls,
hallway chats).

### Fetch Jira Tickets

```bash
# All tickets for a project
chief-of-staff fetch-jira -p PROJ

# Only blocked tickets (for heartbeat/alerts)
chief-of-staff fetch-jira -p PROJ --blockers

# Custom JQL query
chief-of-staff fetch-jira --jql "project = PROJ AND sprint in openSprints()"
```

Output is JSON. Parse the output to extract key, summary, status, assignee, priority.

### Parse VTT Transcript

```bash
chief-of-staff parse-vtt <file.vtt>
```

Strips timestamps and headers, returns clean dialogue with speaker labels.
Use this before analyzing meeting content.

### Task Sweep

```bash
chief-of-staff task-sweep memory/follow-ups.md --days 3
```

Scans follow-ups for overdue items and upcoming deadlines. Returns JSON with
`overdue`, `due_soon`, and `repeat_offenders` arrays.

### Webhook Parse

```bash
echo '<payload>' | chief-of-staff webhook-parse
```

Parses a Jira webhook payload from stdin. Returns structured alert data.

## Error Handling

- If a command fails with missing env vars, check `.env` configuration
- If API calls fail, retry once. If still failing, report the error to owner
- Never silently swallow errors
