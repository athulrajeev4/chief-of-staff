# Skill: pm-notebook

> Memory management SOP — the living notebook that makes the Chief of Staff
> smarter every day.

## Memory Structure

```
memory/
├── YYYY-MM-DD.md          # Daily raw log (append-only)
├── follow-ups.md          # Active commitments tracker
├── people/
│   └── <name>.md          # Per-person context
├── projects/
│   └── <name>.md          # Per-project status
├── briefs/
│   └── YYYY-MM-DD.md      # Generated daily briefs
└── kaizen/
    └── YYYY-MM-DD.md      # Weekly improvement notes
```

## Daily Log

Every significant event gets logged to `memory/YYYY-MM-DD.md`:

```markdown
## 2026-04-12

### Meeting: Sprint Planning
- Rahul committed to API spec by Friday
- Frontend blocked on auth API
- Priya reviewing PRD by Wednesday

### Jira Update
- PROJ-102 moved to Blocked (auth dependency)

### Follow-up Alert
- Rahul's API spec is 2 days overdue
```

## Follow-ups Tracker

Format in `memory/follow-ups.md`:

```markdown
- [ ] Rahul: Send API spec — due: 2026-04-10
- [ ] Priya: Review PRD — due: 2026-04-16
- [x] Amit: Fix deployment script — due: 2026-04-08
```

When updating:
1. New commitments from meetings get appended
2. Completed items get checked off (change `[ ]` to `[x]`)
3. Run `chief-of-staff task-sweep memory/follow-ups.md` to audit

## Per-Person Files

`memory/people/<name>.md` tracks:
- Current commitments
- Historical reliability (on-time vs. late patterns)
- Role and context
- Last interaction

## MEMORY.md Curation

The startup index (`MEMORY.md`) must stay under 200 lines:
1. Promote high-signal daily notes into MEMORY.md
2. Archive resolved items
3. Keep only active priorities, risks, and key people context
4. Dreaming engine assists with automatic consolidation

## Slash Commands

- `/follow-ups` — Show all open follow-ups with status
- `/person <name>` — Show per-person context and commitments
- `/sweep` — Run task sweep and report overdue items

## Using Memory Search

For queries across the full notebook:
```
memory_search "what did Rahul commit to last week"
memory_search "auth API blockers"
```

Prefer `memory_search` over reading individual files when the location is unknown.
