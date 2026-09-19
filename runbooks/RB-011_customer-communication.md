# RB-011: Customer Incident Communication Policy

## Overview
Guidelines for communicating incidents to customers. Purpose: keep trust, maintain transparency, manage expectations.

## Incident Classification & Communication Needs

| Severity | Customer Impact | Time to Notify | Initial Message | Updates |
|----------|-----------------|----------------|-----------------|---------|
| P1 | Payment/checkout down | <10 min | Email + SMS | Every 15 min |
| P2 | Degradation (slow/errors) | <30 min | Email | Every 30 min |
| P3 | Minor issue (no impact) | Within 1 hour | Slack (internal) | As resolved |

## Who Communicates

- **On-call SRE**: Declares incident severity
- **Communications Lead**: (or on-call SRE if unavailable) Sends customer notifications
- **VP Product**: Approves message if P1 lasts >30 min
- **VP Eng**: Approves postmortem message

## Communication Channels

### Email (Primary)
- To: All affected customers (segmented by service)
- Template: See below
- Sent via: Zendesk (audit trail)

### SMS (P1 Only)
- Only for customers opted in
- Include incident ID and status page URL
- Max 160 characters

### Status Page
- Update: `https://status.company.com`
- Must update within 10 min of incident declare
- Never commit to ETAs — use "we are investigating" instead

### Twitter / Social Media
- Communications team approval required
- P1 only, and only after 30 min unresolved
- Example: "We're aware of checkout issues affecting some customers. Our team is investigating. Updates every 15 min at [status page link]"

## Message Templates

### Initial P1 Notification (Checkout Down)
```
Subject: Urgent: Checkout Service Interrupted

Hi [CUSTOMER],

We're currently experiencing issues with our checkout service that may prevent some transactions from completing. Our team is actively investigating and working on a fix.

Incident ID: INC-2026-09-17-001
Status: Investigating
Started: 2026-09-17 14:23 UTC

What we know:
- Checkout requests experiencing 50%+ failure rate
- Payments API unaffected
- Issue does NOT affect stored payment methods

What we're doing:
- Scaling infrastructure to handle load
- Reviewing recent code deployments
- Monitoring recovery in real-time

We will update you every 15 minutes. Follow real-time updates: https://status.company.com

Thank you for your patience.
— The Platform Team
```

### P2 Update (After Initial Incident)
```
Subject: Update: Checkout Issues - Partially Resolved

Hi [CUSTOMER],

We've made progress on the checkout issue. Transactions are now succeeding ~85% of the time, up from 50% at the time of initial report.

Incident ID: INC-2026-09-17-001
Status: Recovering
Duration: 45 minutes

Current impact:
- 15% of checkout requests still timing out
- We're seeing steady improvement every 5 minutes

Next steps:
- Complete rollback of recent deployment (ETA 10 min)
- Validate fix in production (5 min)
- Full resolution expected: 2026-09-17 15:30 UTC

Real-time status: https://status.company.com

— The Platform Team
```

### Resolution Notification
```
Subject: Resolved: Checkout Service - Full Recovery

Hi [CUSTOMER],

We have fully resolved the checkout service disruption. All systems are operating normally.

Incident ID: INC-2026-09-17-001
Duration: 67 minutes
Root cause: Unvalidated code in payment confirmation flow

Recovery steps:
- Rolled back deployment at 15:23 UTC
- Confirmed all systems passing validation at 15:30 UTC
- Monitored metrics for 15 min post-recovery

Postmortem:
We will share a detailed incident postmortem within 48 hours. This will include root cause analysis and preventive measures.

Thank you for your patience.
— The Platform Team
```

## What NOT to Do

❌ Do NOT:
- Blame customer usage patterns
- Promise specific ETAs ("should be fixed by 3pm")
- Discuss internal architecture or team names
- Admit security/privacy breach (redirect to Security team)
- Make up technical details you don't know

✅ Do:
- Be transparent about what you know and don't know
- Acknowledge customer frustration
- Set expectations ("investigating" vs "fixing now")
- Provide status page link for real-time updates
- Share postmortem within 48 hours

## Escalation

**Contact VP Product if:**
- P1 incident lasts >30 minutes
- Multiple services affected
- Requires public statement (social media, press)

**Contact Legal if:**
- Data breach suspected
- Potential SLA violation
- Customer might file a claim

## Post-Incident

### Postmortem Communication (Within 48 hours)
Send to all affected customers with:
1. Timeline of events
2. Root cause (non-technical summary)
3. What we're doing to prevent recurrence
4. Compensation (if applicable, per contract)

Example:
```
Hi [CUSTOMER],

On 2026-09-17 at 14:23 UTC, our checkout service experienced a 67-minute outage affecting ~40% of transactions.

ROOT CAUSE:
A code deployment at 14:05 UTC introduced a bug that caused database connection leaks. Connection pools were exhausted within 15 minutes, blocking all new checkout attempts.

RECOVERY:
We rolled back the deployment at 15:23 UTC. Full service recovery took 7 minutes.

PREVENTION:
- Implementing connection leak detection in pre-deployment tests
- Adding stricter code review requirements for database pooling changes
- Increasing alerting sensitivity for connection pool saturation

COMPENSATION:
Due to the impact, we are crediting your account with 1 month of service fees.

We apologize for the disruption and appreciate your understanding.
— The Platform Team
```

## Related
- RB-010: Incident response escalation
- RB-012: Example postmortem document
- Status page: https://status.company.com
