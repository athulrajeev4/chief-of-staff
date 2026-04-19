# Heartbeat

tasks:

- name: jira-blocker-scan
  interval: 30m
  prompt: "Run `chief-of-staff fetch-jira --blockers`. If any NEW blocked tickets since last check, alert with ticket key, who's blocked, and what's needed. Otherwise HEARTBEAT_OK."

- name: meeting-check
  interval: 2h
  prompt: "Run `chief-of-staff fetch-meetings --hours 4` and `chief-of-staff inbox`. If new meetings or inbox files found, process them using the meeting-processor skill. Otherwise HEARTBEAT_OK."

- name: follow-up-radar
  interval: 4h
  prompt: "Run `chief-of-staff task-sweep memory/follow-ups.md --days 1`. If any critical follow-ups are due today or overdue, alert. Otherwise HEARTBEAT_OK."

# General

- Keep alerts concise: who, what, action needed.
- Do not repeat alerts from the same heartbeat cycle.
- Late night (23:00-08:00): only alert for critical blockers.
