# RB-010: On-Call Escalation & Response

## Overview
Procedures for on-call engineers to respond to incidents and escalate appropriately.

## Alert Response SLA
| Severity | Response | Engage |
|----------|----------|--------|
| P1 (Critical) | 5 minutes | 2 on-call engineers |
| P2 (Warning) | 15 minutes | 1 on-call engineer |
| P3 (Info) | 1 hour | No immediate page |

## P1 Incident Flow (Critical - Customer Impact)

### Phase 1: Triage (First 5 minutes)
1. **Acknowledge** the alert in PagerDuty (starts SLA timer)
2. **Assess** impact:
   - How many customers affected?
   - Is payment processing down? → declare SEV-1
   - Is checkout timing out? → declare SEV-2
3. **Page** a second engineer if you need help
4. **Declare** incident in Slack #incident-alerts:
   ```
   :red_circle: SEV-2 INCIDENT: checkout-api latency spike
   - Started: 2026-09-17 14:23 UTC
   - Impact: ~5% of checkout requests timing out
   - On-call: @alice, @bob
   - War room: https://meet.company.com/incident-123
   ```

### Phase 2: Mitigation (5-15 minutes)
1. **Quick checks** using relevant runbook:
   - For CPU: RB-001 or RB-003
   - For connections: RB-002 or RB-004
   - For deployment: RB-005, RB-006, RB-007
2. **Apply mitigations**:
   - Scale up replicas
   - Increase resource limits
   - Rollback recent deploy
3. **Monitor** recovery in Datadog

### Phase 3: Communication
- Update Slack every 5 minutes with status
- If customer impact, notify via RB-011 (customer comms)
- If still not resolved after 30 min, escalate to Director

## P2 Incident Flow (Warning - No Customer Impact)

### Triage & Mitigation
1. Acknowledge alert within 15 min
2. Investigate using relevant runbook
3. Create Jira ticket if fix required (non-urgent)
4. Post in #ops-warnings with resolution or action taken

## When to Escalate

**Page the next level immediately if:**
- P1 incident not resolved within 10 minutes
- Database replication down
- Multiple services failing simultaneously
- You are unsure of next steps

**Escalation chain:**
1. On-call SRE (paged via alert)
2. SRE Manager (page if #1 unavailable or requests help)
3. VP Engineering (page if SEV-1 > 30 min)

```
# In PagerDuty:
pagerduty trigger --service-id=SERVICE_ID --urgency=high --title="Escalation needed"
```

## Post-Incident

### Immediately after resolution
1. Update incident ticket with:
   - Root cause (if known)
   - Mitigation applied
   - Time to resolve
2. Post-incident update in Slack
3. Keep incident channel open for 1 hour for questions

### Within 24 hours
- Schedule blameless postmortem (all participants)
- Document timeline and findings
- Assign follow-up action items

### Within 1 week
- Complete postmortem write-up
- Share in #incident-postmortems channel
- Create follow-up Jira tickets for preventive measures

## Useful Commands

Check deployment status:
```
kubectl rollout status deployment/{service} -n production
```

Get pod logs:
```
kubectl logs -f deployment/{service} -n production --tail=100
```

Scale replicas:
```
kubectl scale deployment/{service} --replicas=5 -n production
```

## On-Call Schedule
- Schedule: https://pagerduty.com/schedules
- Current on-call: `@on-call-sre` in Slack
- Escalation for questions: @platform-team in #sre channel

## Related Runbooks
- RB-001: Checkout CPU troubleshooting
- RB-002: Checkout connection pool issues
- RB-003: Payments CPU troubleshooting
- RB-004: Payments connection pool issues
- RB-005-007: Deployment & rollback
- RB-011: Customer communication
- RB-012: Example postmortem
