#!/usr/bin/env bash
set -euo pipefail

# Morning brief: 7 AM IST (1:30 UTC), weekdays
# Kaizen research: Friday 6 PM IST (12:30 UTC)
# Uses macOS launchd-style crontab

CRON_MORNING='30 1 * * 1-5 /usr/bin/open "http://127.0.0.1:18789/chat?session=main&prompt=Execute+morning+brief+per+standing+orders."'
CRON_KAIZEN='30 12 * * 5 /usr/bin/open "http://127.0.0.1:18789/chat?session=main&prompt=Execute+kaizen+program+per+standing+orders."'

# Add to crontab without duplicates
(crontab -l 2>/dev/null | grep -v "morning+brief" | grep -v "kaizen+program"; echo "$CRON_MORNING"; echo "$CRON_KAIZEN") | crontab -

echo "Cron jobs installed:"
crontab -l
echo ""
echo "Morning Brief: 7 AM IST, Mon-Fri (opens dashboard with prompt)"
echo "Kaizen Research: 6 PM IST, Friday (opens dashboard with prompt)"
