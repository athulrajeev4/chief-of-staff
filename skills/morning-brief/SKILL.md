# Skill: morning-brief

> The 9-step SOP for generating the daily brief. This is the flagship output.

## Trigger

- Cron: 7 AM IST weekdays (session:morning-brief)
- On-demand: `/brief` slash command

## The 9 Steps

### 1. Gather Raw Data

```bash
chief-of-staff fetch-meetings --hours 24
chief-of-staff inbox
chief-of-staff fetch-jira -p PROJ
chief-of-staff task-sweep memory/follow-ups.md --days 3
```

### 2. Process New Meetings

For each new Granola meeting and each new inbox file, use the
**meeting-processor** skill.

### 3. Extract Signals

From Jira data + processed meetings + follow-up sweep, identify:
- Blocked tickets and their dependencies
- Overdue commitments and who owns them
- New risks that weren't on the radar yesterday
- Status changes on tracked items

### 4. Prioritize (Max 3)

From all signals, select the top 3 priorities. Each priority must:
- Be specific and actionable ("Talk to Rahul about API spec", not "Follow up on things")
- Include why it matters ("Frontend team is blocked")
- Include what to do about it

If nothing is truly urgent, say so. Don't invent priorities.

### 5. Detect Risks

Identify 1-3 risks. Each must have:
- A concrete impact ("If X doesn't happen by Y, Z breaks")
- Who is involved
- What the PM should do about it

### 6. Self-Critique

Before finalizing, ask yourself:
- Am I missing something obvious?
- Are my priorities actually the most important things?
- Would the PM say "I already knew all of this"? If so, dig deeper.
- Is there signal buried in the data that I'm ignoring?

Revise if critique reveals gaps.

### 7. Format Output

```json
{
  "date": "2026-04-12",
  "top_3_priorities": [
    {
      "title": "...",
      "why": "...",
      "action": "..."
    }
  ],
  "risks": [
    {
      "risk": "...",
      "impact": "...",
      "mitigation": "..."
    }
  ],
  "follow_ups": [
    {
      "owner": "...",
      "task": "...",
      "due": "...",
      "status": "overdue|due_soon|on_track"
    }
  ],
  "ignore": ["Items explicitly deprioritized and why"],
  "insight": "One thing the PM would miss without this brief"
}
```

### 8. Self-Evaluate

Score the brief:
- **Signal quality** (1-5): Is this actionable intelligence or noise?
- **Completeness** (1-5): Did I cover everything I should have?
- **Conciseness** (1-5): Is it tight enough to read in 2 minutes?

If any score is below 3, iterate.

### 9. Save and Deliver

1. Save brief to `memory/briefs/YYYY-MM-DD.md`
2. Log to daily notes `memory/YYYY-MM-DD.md`
3. Deliver to owner via configured channel

## Quality Bar

- Max 3 priorities. If everything is a priority, nothing is.
- Every risk must name a concrete impact.
- Every follow-up must name a person and deadline.
- The insight must be something the PM would miss without you.
- No fluff. No hedging. No "it depends."
