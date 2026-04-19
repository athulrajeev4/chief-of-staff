# Chief of Staff

An autonomous PM assistant built on [OpenClaw](https://openclaw.ai). Pulls meeting notes from [Granola](https://granola.ai) and tickets from Jira, generates daily prioritized briefs, tracks follow-ups, alerts on blockers in real-time, and improves itself weekly.

## How It Works

There are two layers: **Python** and **OpenClaw**. Python handles deterministic plumbing — API calls, data parsing, date math. OpenClaw handles all reasoning — signal extraction, prioritization, risk detection, memory management, self-improvement. The agent runs autonomously with persistent standing orders, a structured memory system, and five skills that define its standard operating procedures.

### Data Flow

```
Granola (meetings) ──┐
                     ├──▶ Python CLI ──▶ JSON ──▶ OpenClaw Agent ──▶ Brief / Alerts
Jira (tickets) ──────┘                              │
                                                     ▼
                                              Memory System
                                         (people, projects, follow-ups)
```

### Meeting Notes: Two Access Paths

| Path | Method | Use Case |
|------|--------|----------|
| **Granola REST API** | `chief-of-staff fetch-meetings` CLI | Deterministic pipelines (morning brief, heartbeat checks) |
| **Granola MCP** | OpenClaw MCP protocol | Conversational queries ("What did Sam say about the roadmap?") |

The local inbox (`~/chief-of-staff-inbox/`) serves as a fallback for notes not captured in Granola (ad-hoc calls, hallway chats). Drop `.vtt`, `.txt`, or `.md` files there and the agent picks them up.

## What the Agent Does

### Program 1: Morning Brief (daily, 7 AM IST weekdays)

Pulls the last 24h of Granola meetings and Jira tickets, runs a task sweep for overdue follow-ups, and generates a brief with max 3 priorities, risks with concrete impact, and one insight the PM would miss. Saved to `memory/briefs/` and delivered automatically.

### Program 2: Meeting Processing (event-driven)

When the heartbeat detects new Granola meetings (every 2h) or new inbox files, the agent extracts action items, commitments, and decisions. Updates per-person files (`memory/people/`), per-project files (`memory/projects/`), and the follow-up tracker (`memory/follow-ups.md`).

### Program 3: Follow-up Tracking (continuous, every 4h)

Monitors `memory/follow-ups.md` for overdue items. Escalates when items are 3+ days overdue. Flags patterns when the same person is repeatedly late.

### Program 4: Kaizen (weekly, Friday 6 PM IST)

Self-improvement loop. The agent reviews friction patterns from the week, researches improvements, and proposes changes. It can autonomously update `HEARTBEAT.md` but needs owner approval for skill or standing order changes.

### Heartbeat Checks

| Check | Interval | What it does |
|-------|----------|--------------|
| `jira-blocker-scan` | 30 min | Runs `fetch-jira --blockers`, alerts on new blocked tickets |
| `meeting-check` | 2 hours | Runs `fetch-meetings --hours 4` + `inbox`, processes new meetings |
| `follow-up-radar` | 4 hours | Runs `task-sweep`, alerts on critical overdue items |

## Quick Start

### 1. Clone and Install Python Dependencies

```bash
git clone <repo-url> chief-of-staff
cd chief-of-staff
uv venv --python 3.13
source .venv/bin/activate
uv pip install -e ".[dev]"
```

Requires Python 3.11+ and [`uv`](https://docs.astral.sh/uv/). Dependencies: `requests`, `python-dotenv`.

### 2. Configure API Keys

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```bash
# Granola API — meeting notes + transcripts
# Generate at: Granola desktop app → Settings → Connectors → API keys → Create new key
# Requires Business or Enterprise plan
GRANOLA_API_KEY=grn_your_key_here

# Jira REST API — read-only ticket access
# Generate at: https://id.atlassian.com/manage-profile/security/api-tokens
# Use a classic (unscoped) API token, not a scoped one
JIRA_BASE_URL=https://yourcompany.atlassian.net
JIRA_EMAIL=your.email@company.com
JIRA_API_TOKEN=your_token_here
```

### 3. Run Tests

```bash
pytest -v
```

55 tests covering all modules (Granola client, Jira client, VTT parser, task sweep, webhook parser, integration).

### 4. Install OpenClaw

```bash
curl -fsSL https://openclaw.ai/install.sh | bash
openclaw onboard --install-daemon
```

During onboarding, select a model provider (Gemini, OpenAI, etc.) and configure channels.

### 5. Register Granola MCP

```bash
openclaw mcp set granola '{"url":"https://mcp.granola.ai/mcp","transport":"streamable-http"}'
```

On first use, OpenClaw will open a browser window for Granola OAuth login.

### 6. Deploy Workspace Files

```bash
# Bootstrap files
cp workspace/AGENTS.md workspace/SOUL.md workspace/USER.md \
   workspace/IDENTITY.md workspace/TOOLS.md workspace/BOOT.md \
   workspace/HEARTBEAT.md workspace/MEMORY.md ~/.openclaw/workspace/

# Memory structure
cp -r workspace/memory/ ~/.openclaw/workspace/memory/

# OpenClaw config
cp workspace/openclaw.json ~/.openclaw/openclaw.json

# Skills
cp -r skills/ ~/.openclaw/workspace/skills/
```

### 7. Set Up Cron Jobs

**Preferred: OpenClaw Cron UI** (recommended)

Open `http://127.0.0.1:18789` → Cron Jobs → New Job. Create two jobs:

| Job | Expression | Timezone | Prompt |
|-----|-----------|----------|--------|
| Morning Brief | `0 7 * * 1-5` | `Asia/Kolkata` | Execute morning brief per standing orders... |
| Kaizen | `0 18 * * 5` | `Asia/Kolkata` | Execute kaizen program per standing orders... |

Set both to: Session `Isolated`, Wake mode `Now`, What should run `Run assistant task (isolated)`.

**Fallback: system crontab**

```bash
bash scripts/setup-cron.sh
```

Uses macOS crontab to open the OpenClaw dashboard with the right prompts. Use this if the OpenClaw CLI has pairing issues.

### 8. Install CLI Globally (optional)

```bash
mkdir -p ~/bin
ln -sf "$(pwd)/.venv/bin/chief-of-staff" ~/bin/chief-of-staff
```

Add `~/bin` to your `PATH` if not already there. This lets the OpenClaw agent call the CLI from any directory.

## CLI Reference

### Meeting Commands (Granola API)

```bash
chief-of-staff fetch-meetings --hours 24         # Meetings from the last N hours
chief-of-staff fetch-meetings --after 2026-04-10  # Meetings after a date
chief-of-staff fetch-meetings --before 2026-04-12 # Meetings before a date
chief-of-staff fetch-meetings --note-id not_xxxx  # Fetch a specific note
chief-of-staff fetch-meetings --note-id not_xxxx --transcript  # With full transcript
```

All output is JSON. The `fetch-meetings` command calls the [Granola Personal API](https://docs.granola.ai/help-center/sharing/integrations/personal-api) (`GET /v1/notes`). Rate limit: 5 req/s sustained, 25 burst.

### Jira Commands

```bash
chief-of-staff fetch-jira -p NCX                  # All tickets for a project
chief-of-staff fetch-jira --blockers               # Blocked tickets only
chief-of-staff fetch-jira --jql "project = NCX AND sprint in openSprints()"
```

Uses `POST /rest/api/3/search/jql` with `HTTPBasicAuth` and `nextPageToken` pagination. The client is strictly **read-only** — it never creates, updates, or transitions tickets.

### Utility Commands

```bash
chief-of-staff parse-vtt meeting.vtt               # Strip timestamps from VTT → clean text
chief-of-staff task-sweep follow-ups.md --days 3   # Overdue + upcoming follow-ups as JSON
chief-of-staff inbox                               # Check ~/chief-of-staff-inbox/ for new files
echo '{}' | chief-of-staff webhook-parse           # Parse Jira webhook payload from stdin
```

## Project Structure

```
chief-of-staff/
├── pyproject.toml                    # Build config (hatchling), deps, CLI entry point
├── .env.example                      # API key template
│
├── src/chief_of_staff/               # Python modules — deterministic plumbing only
│   ├── cli.py                        # CLI entry point, subcommand routing
│   ├── granola_client.py             # Granola REST API client (list_notes, get_note)
│   ├── jira_client.py                # Jira REST API client (read-only, POST /search/jql)
│   ├── local_transcripts.py          # Local inbox manager (~~/chief-of-staff-inbox/)
│   ├── vtt_parser.py                 # WebVTT transcript cleaner
│   ├── task_sweep.py                 # Follow-up overdue scanner + pattern detection
│   └── jira_webhook.py               # Jira webhook payload parser
│
├── tests/                            # 55 tests, all TDD (red → green → refactor)
│   ├── test_granola_client.py        # 13 tests: auth, pagination, transcripts, errors
│   ├── test_jira_client.py           # 9 tests: fetch, filter, pagination, auth, no-startAt
│   ├── test_vtt_parser.py            # 9 tests: headers, timestamps, speakers, edge cases
│   ├── test_task_sweep.py            # 12 tests: parse, overdue, due_soon, patterns
│   ├── test_jira_webhook.py          # 7 tests: status change, blocker, malformed
│   └── test_integration.py           # 4 tests: end-to-end pipeline
│
├── fixtures/                         # Sample data for tests
│   ├── sample.vtt
│   ├── sample_jira.json
│   └── sample_jira_webhook.json
│
├── workspace/                        # OpenClaw workspace files (copy to ~/.openclaw/workspace/)
│   ├── AGENTS.md                     # Standing orders — 4 programs with authority/trigger/escalation
│   ├── SOUL.md                       # Agent personality — direct, actionable, concise
│   ├── IDENTITY.md                   # Name (Operator), role, emoji
│   ├── USER.md                       # Owner profile
│   ├── TOOLS.md                      # CLI + MCP tool reference for the agent
│   ├── BOOT.md                       # Startup checklist (task sweep, meeting check, inbox)
│   ├── HEARTBEAT.md                  # 3 periodic checks (blockers 30m, meetings 2h, follow-ups 4h)
│   ├── MEMORY.md                     # Curated startup index (agent-maintained, <200 lines)
│   ├── memory/                       # Structured memory (daily notes, people, projects, follow-ups)
│   └── openclaw.json                 # OpenClaw config (env vars, skill registry)
│
├── skills/                           # OpenClaw skills — agent SOPs (copy to ~/.openclaw/workspace/skills/)
│   ├── chief-of-staff-fetch/SKILL.md # Data gathering: Granola API + CLI + Jira + inbox
│   ├── meeting-processor/SKILL.md    # Meeting → action items → memory updates
│   ├── morning-brief/SKILL.md        # 9-step daily brief generation pipeline
│   ├── pm-notebook/SKILL.md          # Memory management rules and conventions
│   └── kaizen/SKILL.md               # Weekly self-improvement loop
│
└── scripts/
    └── setup-cron.sh                 # Cron job installer (morning brief + kaizen)
```

## OpenClaw Workspace Files Explained

These files live at `~/.openclaw/workspace/` and define how the autonomous agent behaves:

| File | Purpose |
|------|---------|
| `AGENTS.md` | **Standing Orders.** Defines 4 programs (morning brief, meeting processing, follow-up tracking, kaizen) with explicit authority, triggers, approval gates, and escalation rules. Contains red lines: Jira is read-only, no external messages without approval. |
| `SOUL.md` | **Personality.** Direct, no-fluff voice. Max 3 priorities. Every risk has concrete impact. Every follow-up names a person and deadline. |
| `IDENTITY.md` | Agent name ("Operator"), role, emoji. |
| `USER.md` | Owner context so the agent knows who it serves. |
| `TOOLS.md` | Reference card for all available tools — CLI commands, MCP tools, memory search, browser. |
| `BOOT.md` | Startup checklist run on every new session: task sweep, meeting check, inbox check. |
| `HEARTBEAT.md` | Periodic background tasks with intervals and prompts. Three checks: Jira blockers (30m), new meetings (2h), overdue follow-ups (4h). |
| `MEMORY.md` | Living startup index maintained by the agent. Summaries of active priorities, key people, risks, and decisions. |

## Memory System

The agent maintains a structured memory under `~/.openclaw/workspace/memory/`:

```
memory/
├── YYYY-MM-DD.md          # Daily log — raw events, meetings processed, alerts sent
├── follow-ups.md          # Active follow-ups: who, what, when, status
├── people/
│   └── <name>.md          # Per-person: commitments, reliability patterns, context
├── projects/
│   └── <name>.md          # Per-project: status, risks, decisions, stakeholders
├── briefs/
│   └── YYYY-MM-DD.md      # Archived daily briefs
└── kaizen/
    └── YYYY-MM-DD.md      # Weekly improvement proposals
```

`MEMORY.md` at the workspace root is a curated index (under 200 lines) that the agent reads on startup for fast context loading. It is periodically synthesized from daily notes.

## Architecture Decisions

| Decision | Rationale |
|----------|-----------|
| Python for plumbing only | API calls, parsing, and date math are deterministic. No LLM needed for these. Keeps costs down and behavior predictable. |
| OpenClaw for all reasoning | Signal extraction, prioritization, risk detection, natural language generation, self-critique — all handled by the LLM agent. |
| Granola API + MCP dual path | API for reliable, repeatable pipelines (morning brief). MCP for conversational follow-up questions. |
| Local inbox fallback | Not all meetings go through Granola (hallway chats, phone calls). Drop a file and it gets picked up. |
| Jira is read-only | Hard constraint in `AGENTS.md`. The agent monitors but never modifies ticket state. Safety by design. |
| Flat-file Markdown memory | OpenClaw's native memory system uses Markdown files. No database needed. Searchable via `memory_search`. Human-readable and git-friendly. |
| TDD throughout | Every Python module was written test-first. 55 tests cover auth, pagination, parsing, edge cases, and end-to-end pipelines. |
| OpenClaw-native cron | Jobs registered in OpenClaw's Cron UI rather than system crontab. Gives run history, monitoring, and proper agent session context. |

## API Reference

### Granola API

- **Base URL:** `https://public-api.granola.ai`
- **Auth:** Bearer token (`Authorization: Bearer grn_...`)
- **Endpoints used:**
  - `GET /v1/notes` — List notes with date filters and pagination
  - `GET /v1/notes/{note_id}?include=transcript` — Get a single note with optional transcript
- **Rate limit:** 5 req/s sustained, 25 burst
- **Plan required:** Business or Enterprise (for Personal API key)
- **Docs:** https://docs.granola.ai/introduction

### Jira REST API

- **Auth:** HTTP Basic (`email:api_token`)
- **Endpoint used:** `POST /rest/api/3/search/jql` — Search with JQL, read-only. Uses `nextPageToken` pagination.
- **Token type:** Classic (unscoped) API token. Scoped tokens lack permissions for search.
- **Docs:** https://developer.atlassian.com/cloud/jira/platform/rest/v3/

### Granola MCP (OpenClaw)

- **URL:** `https://mcp.granola.ai/mcp`
- **Transport:** Streamable HTTP
- **Auth:** Browser-based OAuth (one-time login)
- **Tools:** `query_granola_meetings`, `list_meetings`, `get_meetings`, `get_meeting_transcript`, `list_meeting_folders`

## Continuing Development

If you are an LLM or developer picking up this project, here is the current state and what to know:

### What's Built and Working

1. **Python CLI** (`chief-of-staff`) with 7 subcommands: `fetch-meetings`, `fetch-jira`, `parse-vtt`, `task-sweep`, `inbox`, `webhook-parse`, and help. All wired, tested, and working against live APIs.
2. **Granola integration** — dual path: REST API client (`granola_client.py`) for deterministic pipelines + MCP for conversational access via OpenClaw.
3. **Jira integration** — read-only client using `POST /search/jql` with classic API token. Pagination, blocker filtering, custom JQL all supported.
4. **Local inbox** (`~/chief-of-staff-inbox/`) — fallback for meeting notes not in Granola. Tracks processed files to avoid duplicates.
5. **OpenClaw workspace** — full set of bootstrap files (AGENTS, SOUL, IDENTITY, USER, TOOLS, BOOT, HEARTBEAT, MEMORY) deployed to `~/.openclaw/workspace/`.
6. **5 skills** — `chief-of-staff-fetch`, `meeting-processor`, `morning-brief`, `pm-notebook`, `kaizen`.
7. **55 passing tests** — all TDD, covering unit + integration.
8. **Cron jobs** — Morning Brief (7 AM IST, Mon-Fri) and Kaizen (6 PM IST, Friday) registered in OpenClaw's native Cron Jobs scheduler.

### Key Design Constraints

- `.env` is loaded from the project root via `Path(__file__).resolve().parent.parent.parent / ".env"` to work regardless of cwd.
- The Granola API only returns notes that have a generated AI summary. Notes still being processed or without summaries return 404 / are excluded from list results.
- Jira uses `HTTPBasicAuth` with a classic API token. Scoped tokens are too restrictive. The `POST /search/jql` endpoint replaced the deprecated `GET /search`. Pagination uses `nextPageToken`/`isLast` (not `startAt`/`total` — the new endpoint rejects `startAt`).
- The agent's red line: Jira is **never** modified. This is enforced in `AGENTS.md` and the client code only exposes read methods.

### Potential Next Steps

- **Jira webhooks** — expose OpenClaw gateway via Tailscale/ngrok for real-time blocker alerts (the parser exists, just needs the webhook URL configured in Jira admin).
- **Richer Granola processing** — use `get_meeting_transcript` to extract speaker-attributed action items, not just summary text.
- **Slack/Notion integration** — Granola has native connectors; could pipe meeting summaries to a shared channel.
- **Git-backed memory** — version the `memory/` folder for audit trail.

## License

MIT
