# RB-006: Payments API - Safe Rollback & Deployment

## Overview
Procedures for deploying new payments-api versions and safely rolling back if needed.

## Prerequisites
- Access to `payments-api` repo and ArgoCD console
- Deployed version is tagged in git (format: `payments-api/v1.2.3`)

## Deployment Checklist
1. Code review completed and merged to `main`
2. CI pipeline passed (unit tests, integration tests, SAST, PCI compliance checks)
3. On-call SRE notified of planned deployment
4. Maintenance window scheduled if high-risk (major refactor, DB schema change)

## Standard Deployment (Low Risk)
1. Tag release:
   ```
   git tag payments-api/v1.2.3
   git push origin payments-api/v1.2.3
   ```
2. Monitor ArgoCD sync:
   ```
   argocd app get payments-api-prod --refresh
   ```
3. Wait for all replicas to become Ready (watch pods)
4. Smoke tests:
   ```
   curl -X POST https://api.prod/payments/authorize \
     -d '{"amount":"100.00","currency":"USD"}' -H "Authorization: Bearer $TEST_TOKEN"
   ```
5. If all green, deployment complete. Monitor metrics for 10 minutes.

## Rollback Procedure (Emergency)
**Use if:** Active incidents, error rate spike, latency degradation post-deploy

### Immediate action (30 seconds)
```
# Revert to previous version
git revert HEAD
git tag payments-api/v1.2.2-hotfix
git push origin payments-api/v1.2.2-hotfix
```

### Verify rollback
1. ArgoCD will auto-sync within 2 minutes
2. Monitor: `kubectl rollout status deployment/payments-api -n production`
3. Confirm via metrics and error rate drop

### Post-rollback
- Create incident ticket
- Schedule blameless postmortem within 24 hours
- DO NOT deploy again until root cause identified

## Database Migration Safety
- If deploy includes schema changes, test on staging first
- Use forward-compatible schema patterns (add columns, add indexes, before code uses)
- Never drop columns or constraints in the same release

## Monitoring During Deploy
Watch these metrics for 15 minutes post-deploy:
- `payments_api_http_requests_total` (error rate)
- `payments_api_latency_p95` (response time)
- `payments_api_db_connections` (pool utilization)

## Communication
- Announce deployment in `#incident-alerts` Slack channel
- Post rollback in same channel immediately
- Include deployed version and expected changes

## Related
See RB-010 for on-call escalation if deployment goes wrong
