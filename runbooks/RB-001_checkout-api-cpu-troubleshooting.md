# RB-001: Checkout API - CPU Troubleshooting

## Overview
This runbook covers high CPU usage on the checkout-api service.

## Symptoms
- CPU utilization above 80% sustained for >5 minutes
- Alert: `checkout_api_cpu_high`
- API response times degrading
- Increased error rates on `/checkout/confirm` endpoint

## Quick Diagnosis (5 min)
1. SSH to checkout-api pod:
   ```
   kubectl exec -it <pod> -n production -- /bin/bash
   ```
2. Check top processes:
   ```
   top -o %CPU
   ```
3. Look for runaway Java threads (GC activity) or stuck business logic

## Common Causes
1. **N+1 query loop** - Most common. Check recent deploys for new code in payment confirmation flow
2. **Excessive logging** - Debug mode left on. Check `LOG_LEVEL` env var (should be `WARN`)
3. **Memory pressure** - Low heap space forcing full GC cycles. Check `jstat -gc`
4. **Slow cart validation** - Inventory service latency cascading

## Resolution Steps
### Step 1: Quick mitigation
- Scale up checkout-api replicas to 5 (from 3)
- Drain traffic to healthy instances

### Step 2: Root cause
- Check git log for recent commits to `checkout-service/`
- Review CloudWatch logs for patterns around CPU spike timestamp
- Run: `jcmd <pid> GC.heap_dump_name /tmp/heap.bin` and analyze

### Step 3: Fix
- Most likely: revert last 2 commits to checkout-service
- Rollback to previous stable version (see RB-005)
- If new code needed: add db indexes or query optimization

## Escalation
If CPU remains >70% after rollback, page on-call SRE. May indicate infrastructure issue.
