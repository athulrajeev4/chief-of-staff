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

### Step 2: Extract structured information

From the cleaned dialogue, identify:

1. **Action items**: Who committed to do what, and by when?
2. **Decisions made**: What was decided? By whom?
3. **Risks surfaced**: Any blockers, concerns, or deadline risks mentioned?
4. **Open questions**: Anything left unresolved?

### Step 3: Update follow-ups

For each action item extracted:
- Append to `memory/follow-ups.md` with format:
  `- [ ] Owner: Task — due: YYYY-MM-DD`
- If no explicit deadline was mentioned, flag as "no deadline given" and
  suggest the owner set one

### Step 4: Update per-person files

For each person who made a commitment:
- Update `memory/people/<name>.md` with the new commitment
- Note the meeting date and context

### Step 5: Log to daily notes

Append a meeting summary to `memory/YYYY-MM-DD.md`:
```markdown
### Meeting: [Meeting Name/Topic]
- Key decisions: ...
- Action items: ...
- Risks: ...
```

### Step 6: Flag urgency

If any extracted item is:
- A blocker affecting multiple people
- A deadline within 24 hours
- A contradiction with known commitments

Then alert immediately, don't wait for the next brief.

## Quality Checks

- Every action item must have an owner (person name, not "someone")
- Ambiguous commitments ("I'll try to...") should be flagged for owner review
- If two people committed to the same thing, flag the overlap
