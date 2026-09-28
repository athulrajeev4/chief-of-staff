# Chief of Staff

An autonomous PM assistant built on [OpenClaw](https://openclaw.ai). Integrates with Granola (meetings), Jira (tickets, sprints, customer feedback), Confluence (documentation), and Jira Product Discovery (roadmap). Configurable for any PM — plug in your context and go.

## Architecture

```
chief-of-staff.yaml          ──▶  generator.py  ──▶  OpenClaw Workspace
(your config)                     (Jinja2)           (AGENTS.md, TOOLS.md, skills/, etc.)

Granola (meetings)  ──┐
Jira (tickets)      ──┤
Confluence (docs)   ──┼──▶  Python CLI  ──▶  JSON  ──▶  OpenClaw Agent  ──▶  Briefs / Alerts
JPD (roadmap)       ──┤                                      │
Competitors (web)   ──┘                                      ▼
                                                       Memory System
                                                  (sprints, signals, decisions, ...)
```

Two layers: **Python** handles deterministic plumbing (API calls, data parsing). **OpenClaw** handles all reasoning (signal extraction, prioritization, risk detection, self-improvement). A central YAML config drives everything — workspace files are generated with feature flags, so only what you've enabled gets deployed.

## What the Agent Does

### Always-On Programs

| # | Program | Trigger | What it does |
|---|---------|---------|-------------|
| 1 | Morning Brief | Daily 7:00 AM | Pulls meetings, tickets, follow-ups. Generates max-3-priority brief with risks and insights. |
| 2 | Meeting Processing | Event-driven (2h heartbeat) | Classifies meeting type (sprint, roadmap, 1:1, standup), extracts action items, decisions, dependencies. Updates memory. |
| 3 | Follow-up Tracking | Every 4h | Monitors overdue commitments. Flags patterns when the same person is repeatedly late. |
| 4 | Kaizen | Friday 6 PM | Self-improvement loop. Reviews friction patterns, proposes changes. Can auto-update heartbeats. |

### Feature Programs (enabled via config)

| # | Program | Trigger | What it does |
|---|---------|---------|-------------|
| 5 | Sprint Tracking | Daily 8:30 AM | Per-team sprint health: completion %, at-risk items, velocity trends, overloaded assignees. |
| 6 | Customer Feedback | Monday 8:00 AM | Clusters SUPPORT/FEEDBACK tickets into themes, detects emerging issues, extracts feature requests with sentiment. |
| 7 | Competitive Intel | Daily 9:00 AM | Monitors competitor changelogs and blogs via browser. Classifies significance. Alerts on major moves. |
| 8 | Documentation Sync | Daily (with brief) | Reads PRDs and competitive docs from Confluence. |
| 9 | Roadmap Tracking | Weekly | Tracks JPD ideas, detects priority/score changes, cross-references with sprint and customer signals. |
| 10 | Decision Log | After every meeting | Scans transcripts for decisions. Records who, what, when, context, rejected alternatives. |

### Heartbeat Checks

| Check | Interval | What it does |
|-------|----------|-------------|
| `jira-blocker-scan` | 30 min | Alerts on new blocked tickets |
| `meeting-check` | 2 hours | Processes new Granola meetings and inbox files |
| `follow-up-radar` | 4 hours | Alerts on overdue follow-ups |
| `sprint-check` | 4 hours | Flags at-risk sprint items |
| `competitive-scan` | 24 hours | Scans competitor URLs for updates |
| `feedback-pulse` | 24 hours | Detects emerging customer feedback themes |

## Quick Start

### 1. Install

```bash
git clone https://github.com/athulrajeev4/chief-of-staff.git
cd chief-of-staff
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Requires Python 3.11+. Dependencies: `requests`, `python-dotenv`, `pyyaml`, `jinja2`.

### 2. Configure API Keys

```bash
cp .env.example .env
```

Fill in your credentials:

| Variable | Where to get it |
|----------|----------------|
| `GRANOLA_API_KEY` | Granola desktop app → Settings → Connectors → API keys |
| `JIRA_BASE_URL` | `https://yourcompany.atlassian.net` |
| `JIRA_EMAIL` | Your Atlassian email |
| `JIRA_API_TOKEN` | [Atlassian API tokens](https://id.atlassian.com/manage-profile/security/api-tokens) — use a classic (unscoped) token |

Jira credentials also cover Confluence and JPD (same Atlassian auth).

### 3. Configure Your Context

**Option A: Interactive wizard**

```bash
chief-of-staff init
```

Walks you through name, company, feature selection, and auto-deploys.

**Option B: Edit the YAML directly**

Edit `chief-of-staff.yaml` with your details. Use `discover-fields` to find Jira custom field IDs:

```bash
chief-of-staff discover-fields
```

This queries your Jira instance and prints the Team field ID, JPD project keys, and scoring field IDs.

### 4. Deploy Workspace

```bash
chief-of-staff deploy
```

Generates all OpenClaw workspace files (`AGENTS.md`, `TOOLS.md`, `HEARTBEAT.md`, skills, memory directories) tailored to your config, and deploys them to `~/.openclaw/workspace/`.

Preview without writing:

```bash
chief-of-staff deploy --dry-run
```

### 5. Install OpenClaw

```bash
curl -fsSL https://openclaw.ai/install.sh | bash
openclaw onboard --install-daemon
```

### 6. Run Tests

```bash
pytest -v
```

217 tests covering all modules.

## CLI Reference

### Core Commands

```bash
chief-of-staff fetch-meetings --hours 24          # Meetings from the last N hours
chief-of-staff fetch-meetings --note-id not_xxxx --transcript  # Specific meeting with transcript
chief-of-staff fetch-jira -p PROJ                   # Jira tickets for a project
chief-of-staff fetch-jira --jql "sprint in openSprints()"     # Custom JQL
chief-of-staff fetch-jira --blockers               # Blocked tickets only
chief-of-staff parse-vtt meeting.vtt               # Clean VTT transcript
chief-of-staff task-sweep follow-ups.md --days 3   # Overdue follow-ups
chief-of-staff inbox                               # Check local inbox for notes
echo '{}' | chief-of-staff webhook-parse           # Parse Jira webhook from stdin
```

### Feature Commands (when enabled)

```bash
chief-of-staff sprint-status                       # Sprint health for all teams
chief-of-staff sprint-status --team "AI Employee"  # Single team
chief-of-staff sprint-status --format summary      # Human-readable output
chief-of-staff feedback-summary --days 7           # Customer feedback digest
chief-of-staff feedback-summary --type SUPPORT       # Filter by issue type
chief-of-staff confluence-search --space AI         # Search Confluence space
chief-of-staff confluence-search --label prd        # Filter by label
chief-of-staff confluence-page --id 12345          # Fetch a specific page
chief-of-staff competitive-scan --list             # List configured competitors
chief-of-staff competitive-scan --competitor Intercom  # Scan one competitor
chief-of-staff roadmap-ideas                       # All JPD ideas
chief-of-staff roadmap-ideas --changed-since 7     # Recently changed ideas
chief-of-staff decisions --days 30                 # Recent decisions
chief-of-staff decisions --search "auth API"       # Search decision log
```

### Meta Commands

```bash
chief-of-staff init                                # Interactive setup wizard
chief-of-staff deploy                              # Generate + deploy workspace
chief-of-staff deploy --dry-run                    # Preview without writing
chief-of-staff discover-fields                     # Find Jira custom field IDs
chief-of-staff discover-fields --all               # Show all custom fields
```

## Configuration

Everything is driven by `chief-of-staff.yaml`:

```yaml
user:
  name: "Your Name"
  role: "Product Manager"
  company: "Your Company"
  timezone: "UTC"

features:
  sprint_tracking: true       # Program 5: daily sprint health
  customer_feedback: true     # Program 6: weekly feedback digest
  competitive_intel: true     # Program 7: daily competitor monitoring
  confluence: true            # Program 8: documentation sync
  roadmap_jpd: true           # Program 9: JPD roadmap tracking
  decision_log: true          # Program 10: decision extraction

integrations:
  meetings: granola           # granola | fireflies | otter | none
  tickets: jira               # jira | linear | asana | none
  docs: confluence            # confluence | notion | google-docs | none
  messaging: telegram         # telegram | slack | none

jira:
  projects: ["PROJ"]
  team_field: "customfield_12345"
  teams: ["Team Alpha", "Team Beta"]
  customer_feedback:
    issue_types:
      - name: "Bug"
        label: "Customer-reported bugs"
        signal_type: "support"
      - name: "Feature Request"
        label: "Feature requests"
        signal_type: "feedback"
```

Feature flags control which programs, skills, heartbeats, CLI commands, and memory directories are deployed. Disable a feature and its entire footprint disappears from the workspace.

## Project Structure

```
chief-of-staff/
├── chief-of-staff.yaml              # Your configuration
├── pyproject.toml                    # Build config, deps, CLI entry point
├── .env.example                      # API key template
│
├── src/chief_of_staff/
│   ├── cli.py                        # Thin loader: registers core + feature commands
│   ├── config.py                     # YAML config loader with typed accessors
│   ├── generator.py                  # Jinja2 workspace renderer
│   ├── core/                         # Always-loaded modules
│   │   ├── granola_client.py         # Granola REST API
│   │   ├── jira_client.py            # Jira REST API (read-only)
│   │   ├── vtt_parser.py             # VTT transcript cleaner
│   │   ├── task_sweep.py             # Follow-up scanner
│   │   ├── local_transcripts.py      # Local inbox manager
│   │   └── jira_webhook.py           # Webhook payload parser
│   └── features/                     # Plugin modules (loaded by feature flag)
│       ├── sprint/                   # Sprint tracking (client + commands)
│       ├── feedback/                 # Customer feedback (client + commands)
│       ├── confluence/               # Confluence integration (client + commands)
│       ├── competitive/              # Competitive monitoring (monitor + commands)
│       ├── roadmap/                  # JPD roadmap (client + commands)
│       └── decisions/                # Decision log (store + commands)
│
├── workspace/templates/              # Jinja2 templates for workspace generation
│   ├── AGENTS.md.j2                  # Standing orders (conditional programs)
│   ├── TOOLS.md.j2                   # CLI reference (conditional sections)
│   ├── HEARTBEAT.md.j2              # Heartbeat checks (conditional tasks)
│   ├── BOOT.md.j2, USER.md.j2, MEMORY.md.j2, SOUL.md.j2, IDENTITY.md.j2
│   ├── openclaw.json.j2             # OpenClaw config with skill registry
│   └── skills/                       # Feature skill templates
│       ├── sprint-tracker/
│       ├── customer-signals/
│       ├── competitive-intel/
│       └── roadmap-tracker/
│
├── skills/                           # Core skills (always deployed)
│   ├── chief-of-staff-fetch/
│   ├── meeting-processor/
│   ├── morning-brief/
│   ├── pm-notebook/
│   └── kaizen/
│
└── tests/                            # 217 tests
    ├── test_config.py, test_generator.py, test_init_deploy.py, test_plugin_discovery.py
    ├── test_granola_client.py, test_jira_client.py, test_vtt_parser.py, ...
    └── features/                     # Per-feature test suites
        ├── test_sprint.py, test_feedback.py, test_confluence.py
        ├── test_competitive.py, test_roadmap.py, test_decisions.py
```

## Plugin Architecture

Each feature is a self-contained package under `features/`. No feature imports from another feature — they only import from `core/` and `config`. This means:

- Features can be developed in parallel without merge conflicts
- Disabling a feature via config cleanly removes all its touchpoints
- Adding a new feature is just creating a new `features/<name>/` package

Every feature package exports one function: `register_commands(subparsers, config)`.

## Memory System

```
memory/
├── YYYY-MM-DD.md       # Daily log (always)
├── follow-ups.md       # Active commitments (always)
├── people/             # Per-person context (always)
├── projects/           # Per-project status (always)
├── briefs/             # Archived daily briefs (always)
├── kaizen/             # Weekly improvement notes (always)
├── sprints/            # Sprint snapshots (if sprint_tracking)
├── signals/            # Customer feedback digests (if customer_feedback)
├── competitors/        # Per-competitor profiles (if competitive_intel)
├── roadmap/            # Roadmap snapshots (if roadmap_jpd)
└── decisions/          # Decision records (if decision_log)
```

## Architecture Decisions

| Decision | Rationale |
|----------|-----------|
| Config-driven workspace generation | Any PM can `init` + `deploy`. No hardcoded company names, team names, or field IDs. |
| Plugin architecture for features | Parallel development, clean enable/disable, no merge conflicts. |
| Python for plumbing, OpenClaw for reasoning | API calls and parsing are deterministic. Prioritization, risk detection, and NL generation are not. |
| Jinja2 templates | Conditional programs, heartbeats, skills, and memory dirs based on feature flags. |
| Jira is read-only | Hard constraint in `AGENTS.md` and code. The agent monitors but never modifies. Same for Confluence and JPD. |
| Flat-file Markdown memory | OpenClaw-native. Searchable, human-readable, git-friendly. No database. |
| 217 tests, all TDD | Every module written test-first. Covers config parsing, workspace generation, plugin discovery, and all feature clients. |

## API Reference

### Granola API

- **Base URL:** `https://public-api.granola.ai`
- **Auth:** Bearer token (`Authorization: Bearer grn_...`)
- **Endpoints:** `GET /v1/notes` (list), `GET /v1/notes/{id}?include=transcript` (detail)
- **Rate limit:** 5 req/s sustained, 25 burst
- **Plan required:** Business or Enterprise

### Jira REST API

- **Auth:** HTTP Basic (`email:api_token`) — also covers Confluence and JPD
- **Endpoint:** `POST /rest/api/3/search/jql` — read-only search with `nextPageToken` pagination
- **Token type:** Classic (unscoped). Scoped tokens lack search permissions.
- **Agile API:** `GET /rest/agile/1.0/board/{id}/sprint?state=active` for sprint metadata

### Confluence REST API

- **Base URL:** Same Jira domain + `/wiki`
- **Endpoint:** `GET /wiki/rest/api/content/search?cql=...` (CQL search), `GET /api/v2/pages/{id}` (page detail)

### Granola MCP (OpenClaw)

- **URL:** `https://mcp.granola.ai/mcp`
- **Transport:** Streamable HTTP
- **Auth:** Browser-based OAuth (one-time)

## License

MIT
