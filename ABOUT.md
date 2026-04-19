# Chief of Staff: Autonomous PM Assistant - Vibe Coded

### Overview

I built Chief of Staff to solve a problem every Product Manager has: spending the first hour of the day just figuring out what happened, who owes what, and what is actually on fire. Meetings happen, people make commitments, tickets get blocked, and none of it connects unless you manually track everything. I wanted an AI that watches all of it and tells me the three things that matter most before I even open my laptop.

**Github:**

[https://github.com/athulrajeev4/chief-of-staff](https://github.com/athulrajeev4/chief-of-staff)

---

### The Idea

My mornings as a PM looked like this. Open Jira, scroll through 40 tickets trying to remember which ones changed. Open Granola, skim through yesterday's meeting notes looking for action items someone mentioned. Check Slack for anything urgent. Try to remember if Rahul ever sent that API spec he promised three days ago. Mentally piece together what the day should look like.

By the time I figured out what actually needed attention, the first meeting was already starting.

The tools were all there. Jira had the tickets. Granola had the meeting notes. My brain had the context. But nothing connected them. No tool could tell me "Rahul's spec is 2 days late and it is blocking the frontend team and the sprint goal is at risk."

I realized I did not need another dashboard. I needed a Chief of Staff. Someone who watches everything, remembers who said what, tracks every commitment, and shows up every morning with a clear brief: here is what matters, here is what is at risk, here is what you need to do about it.

---

### The Goal

Build an autonomous agent that pulls meeting notes from Granola, tickets from Jira, and follow-ups from its own memory, then reasons about what matters and delivers:

- a daily brief with exactly 3 priorities
- risks with concrete impact, not vague warnings
- follow-ups that name a person and a deadline
- one insight the PM would miss without it

---

### Who It Is For

Chief of Staff is for PMs who are drowning in context.

- **Product Managers** who sit in 5+ meetings a day and cannot track every commitment people make
- **Team leads** who need to know which tickets are actually blocked versus just slow
- **Anyone managing cross-functional work** where things slip through cracks between tools

---

### Problems Solved

- Spending the first hour of the day reconstructing what happened yesterday across meetings, Jira, and Slack
- Missing commitments people made in meetings because nobody wrote them down properly
- Not knowing a ticket has been blocked for 3 days because nobody escalated it
- Treating every Jira update as equally important when most of them are noise
- Losing track of who owes what and when, then awkwardly asking in the next standup

---

### How Chief of Staff Works

**Connect**

Authenticate once with Granola (API key) and Jira (API token). Credentials stay local in a `.env` file that never touches the repo.

**Deploy**

Copy the workspace files and skills to OpenClaw, set up two cron jobs, and the agent is live.

**Gather**

Every morning at 7 AM, the agent pulls the last 24 hours of meeting notes from Granola, current Jira tickets, and scans its follow-up tracker for overdue items. Throughout the day, heartbeat checks run every 30 minutes for Jira blockers, every 2 hours for new meetings, and every 4 hours for overdue follow-ups.

**Reason**

The OpenClaw agent processes everything through five skills:

- The **Fetch** skill gathers raw data from Granola API, Jira, and the local inbox
- The **Meeting Processor** extracts action items, commitments, and decisions from each meeting
- The **Morning Brief** skill synthesizes everything into a prioritized daily brief
- The **PM Notebook** manages the structured memory system across people, projects, and follow-ups
- The **Kaizen** skill runs weekly self-improvement, reviewing friction patterns and proposing changes

**Remember**

Every meeting, every commitment, every pattern gets stored in a structured Markdown memory system. Per-person files track reliability patterns. Per-project files track risks and decisions. After a few weeks, the agent knows that Rahul tends to underestimate timelines and that the frontend team always gets blocked on API specs.

**Deliver**

A clean morning brief arrives with three sections:

- Top 3 Priorities: what to act on, with specific actions
- Risks: what could go wrong, with concrete impact and mitigation
- Follow-ups: who owes what by when, with overdue items flagged

---

### Key Features

- **Decision focus**
    Max 3 priorities per brief. If everything is a priority, nothing is. The agent forces rank ordering.
- **Commitment tracking**
    Extracts "I will send the spec by Friday" from meeting transcripts and holds people to it. Flags when items go overdue.
- **Pattern detection**
    If the same person is late on 3+ items, the agent flags the pattern instead of treating each as isolated.
- **Jira is read-only**
    Hard safety constraint. The agent monitors tickets but never creates, updates, or transitions them. No accidental state changes.
- **Dual meeting access**
    Granola REST API for reliable automated pipelines. Granola MCP for conversational follow-up questions like "What did Sam say about the timeline?"
- **Self-improving**
    Weekly Kaizen program reviews what friction happened, what slipped, and what the agent could do better. It can autonomously tune its own monitoring intervals.
- **Memory that compounds**
    The longer it runs, the sharper it gets. Week one briefs are generic. Week four briefs reference patterns from three sprints ago.

---

### Technical Details

Chief of Staff is built as a two-layer system: Python for deterministic plumbing and OpenClaw for all reasoning.

- **Agent platform**
    OpenClaw autonomous agent with standing orders (AGENTS.md), personality (SOUL.md), 5 skills, heartbeat monitoring, and a structured Markdown memory system.
- **Meeting data**
    Granola Personal API (`GET /v1/notes`, `GET /v1/notes/{id}?include=transcript`) for automated pipelines. Granola MCP (Streamable HTTP transport with OAuth) for conversational queries through OpenClaw.
- **Ticket data**
    Jira REST API v3 (`POST /rest/api/3/search/jql`) with HTTP Basic auth and `nextPageToken` pagination. Strictly read-only. Classic API token.
- **Python CLI**
    7 subcommands: `fetch-meetings`, `fetch-jira`, `parse-vtt`, `task-sweep`, `inbox`, `webhook-parse`. All output JSON for the agent to consume. Built with `argparse`, `requests`, `python-dotenv`.
- **Testing**
    55 tests written test-first (TDD). Covers API clients (auth, pagination, error handling), parsers (VTT, webhooks), task sweep logic, and end-to-end integration.
- **Scheduling**
    OpenClaw native Cron Jobs for morning brief (7 AM IST, weekdays) and kaizen (Friday 6 PM IST). Heartbeat system for continuous monitoring at 30m, 2h, and 4h intervals.
- **Memory architecture**
    Flat-file Markdown: daily logs, per-person files, per-project files, follow-up tracker, archived briefs. Curated index (MEMORY.md) under 200 lines for fast context loading. Searchable via OpenClaw `memory_search`.
- **Local fallback**
    `~/chief-of-staff-inbox/` for meeting notes not captured in Granola. Drop a `.vtt`, `.txt`, or `.md` file and the agent picks it up on the next heartbeat cycle.

