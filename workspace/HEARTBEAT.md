# Heartbeat

tasks:

- name: jira-blocker-scan
  interval: 30m
  prompt: "Run `chief-of-staff fetch-jira --blockers`. If any NEW blocked tickets since last check, alert with ticket key, who's blocked, and what's needed. Otherwise HEARTBEAT_OK."

- name: transcript-check
  interval: 2h
  prompt: "Run `chief-of-staff fetch-transcripts -o transcripts`. If new transcripts found, process them using the meeting-processor skill. Otherwise HEARTBEAT_OK."

- name: follow-up-radar
  interval: 4h
  prompt: "Run `chief-of-staff task-sweep memory/follow-ups.md --days 1`. If any critical follow-ups are due today or overdue, alert. Otherwise HEARTBEAT_OK."

# General

- Keep alerts concise: who, what, action needed.
- Do not repeat alerts from the same heartbeat cycle.
- Late night (23:00-08:00): only alert for critical blockers.
