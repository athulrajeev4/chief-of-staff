# Skill: kaizen

> Weekly improvement loop. Identify friction, research solutions, propose changes.

## Trigger

- Cron: Friday 6 PM IST (session:kaizen)
- On-demand: `/kaizen` slash command

## Pipeline

### 1. Review the Week

Search memory for patterns:
```
memory_search "friction OR blocker OR failed OR retry"
memory_search "repeated OR pattern OR again"
```

Look for:
- Tasks that failed or needed retries
- Heartbeat checks that found the same issue repeatedly
- Follow-ups that went overdue multiple times
- Anything that felt clunky or manual

### 2. Identify Top 3 Friction Points

Rank by impact: what's costing the most time or causing the most risk?

### 3. Research Solutions

Use the **browser** tool to:
- Check ClawHub for relevant community skills
- Search OpenClaw docs for features that could help
- Look for automation patterns others have used

### 4. Draft Proposals

For each friction point, propose a concrete fix:

```markdown
### Friction: [description]
**Impact:** [what it costs]
**Proposal:** [specific fix]
**Effort:** low / medium / high
**Approval needed:** yes / no
```

### 5. Self-Implement (Where Allowed)

For changes within autonomous authority:
- Tune HEARTBEAT.md intervals or prompts
- Update memory file structure
- Adjust skill prompts

For changes requiring approval:
- Draft the change
- Present to owner for review
- Wait for explicit approval

### 6. Log Results

Save to `memory/kaizen/YYYY-MM-DD.md`:
- Friction points identified
- Proposals made
- Changes implemented
- Changes pending approval

## Boundaries

- Can rewrite HEARTBEAT.md autonomously
- Cannot modify AGENTS.md or SOUL.md without approval
- Cannot modify skills without approval
- Cannot add new external integrations without approval
