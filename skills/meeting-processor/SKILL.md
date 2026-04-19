# Skill: meeting-processor

> Process Granola meetings and inbox notes into structured intelligence:
> action items, commitments, risks, and memory updates.

## When to Use

- Heartbeat detects new Granola meetings or inbox files
- Morning brief pipeline triggers meeting processing
- User asks to process a specific meeting

## Processing Pipeline

### Step 1: Get meeting content

For Granola meetings, use the meeting summary from `fetch-meetings` output.
For richer analysis, fetch the full transcript:

```bash
chief-of-staff fetch-meetings --note-id not_xxxx --transcript
```

For inbox `.vtt` files, clean the transcript:

```bash
chief-of-staff parse-vtt <file.vtt>
```

For inbox `.txt` or `.md` files, use the content directly from `inbox` output.

### Step 2: Classify meeting type

Determine the meeting type from the title, attendees, and content:

| Type | Signals | Processing Focus |
|------|---------|-----------------|
| **Sprint planning** | "sprint", "planning", "grooming" in title; engineering team attendees | Scope commitments, capacity, sprint goals |
| **Roadmap** | "roadmap", "strategy", "quarterly" in title; leadership attendees | Timeline commitments, priority decisions, dependencies |
| **1:1** | Exactly 2 attendees | Personal commitments, blockers, career items |
| **Standup** | "standup", "daily" in title; short duration | Blockers, status updates, handoffs |
| **General** | Anything else | Standard extraction below |

Use calendar metadata (attendees, title) from `fetch-meetings` output to classify.
The type determines which extraction rules apply in the next step.

### Step 3: Extract structured information

From the cleaned dialogue, identify:

1. **Action items**: Who committed to do what, and by when?
2. **Decisions made**: What was decided? By whom? What alternatives were considered?
3. **Risks surfaced**: Any blockers, concerns, or deadline risks mentioned?
4. **Open questions**: Anything left unresolved?
5. **Dependencies called out**: Cross-team or cross-system dependencies mentioned?

**Type-specific extraction:**

- **Sprint planning**: Extract sprint goals, committed stories, capacity flags
- **Roadmap**: Extract timeline commitments, priority changes, dependency call-outs
- **1:1**: Extract personal action items, escalations, feedback given/received
- **Standup**: Extract blockers and handoffs only (keep brief)

### Step 4: Update follow-ups

For each action item extracted:
- Append to `memory/follow-ups.md` with format:
  `- [ ] Owner: Task — due: YYYY-MM-DD`
- If no explicit deadline was mentioned, flag as "no deadline given" and
  suggest the owner set one

### Step 5: Update per-person files

For each person who made a commitment:
- Update `memory/people/<name>.md` with the new commitment
- Note the meeting date and context

### Step 6: Log decisions

For each decision extracted, record in `memory/decisions.md` (or the decision log if enabled):
- **What**: The decision made
- **Who**: Decision maker(s)
- **When**: Date and meeting name
- **Context**: Why this was decided
- **Alternatives rejected**: What other options were discussed

### Step 7: Flag dependencies

If a dependency is called out in a meeting:
- Check if a corresponding Jira ticket exists
- If not, flag: "Dependency on [X] mentioned in [meeting] but no ticket exists"
- Log to `memory/follow-ups.md` with the dependency owner

### Step 8: Log to daily notes

Append a meeting summary to `memory/YYYY-MM-DD.md`:
```markdown
### Meeting: [Meeting Name/Topic]
- Key decisions: ...
- Action items: ...
- Risks: ...
```

### Step 9: Flag urgency

If any extracted item is:
- A blocker affecting multiple people
- A deadline within 24 hours
- A contradiction with known commitments

Then alert immediately, don't wait for the next brief.

## Quality Checks

- Every action item must have an owner (person name, not "someone")
- Ambiguous commitments ("I'll try to...") should be flagged for owner review
- If two people committed to the same thing, flag the overlap
