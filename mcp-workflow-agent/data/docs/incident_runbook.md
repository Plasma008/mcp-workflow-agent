# Incident Runbook

## Severity levels
- **P1**: customer-facing outage or data loss. Response time target: 15 minutes, around the clock.
- **P2**: major feature degraded with a workaround available. Response time target: 4 hours during business hours.
- **P3**: minor issue. Handled in the normal sprint.

## Escalation path for P1
1. Page the on-call engineer immediately.
2. If there is no acknowledgement within 10 minutes, escalate to the Engineering Manager.
3. Open an incident channel named `inc-<date>-<short-name>` and post status updates every 30 minutes.

## After the incident
Write a blameless postmortem within 5 business days and review it in the weekly reliability meeting.
