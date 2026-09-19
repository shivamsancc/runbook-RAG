# RB-012: Incident Postmortem - Checkout API Outage (2026-08-10)

## Incident Summary
- **Incident ID:** INC-2026-08-10-001
- **Date & Time:** August 10, 2026, 14:23 - 15:43 UTC (80 minutes)
- **Severity:** SEV-1 (P1)
- **Services Affected:** checkout-api, partial impact to payments-api
- **Customer Impact:** ~30,000 failed transactions, $2.1M in lost revenue
- **Root Cause:** Connection pool exhaustion cascading from unoptimized database query

## Timeline

| Time | Event |
|------|-------|
| 08-10 13:45 | Deployment of checkout-service v1.8.3 to production |
| 08-10 14:23 | Alert: `checkout_api_http_latency_p95` spike to 2.3s |
| 08-10 14:25 | Alert: `checkout_api_conn_pool_saturation` |
| 08-10 14:27 | On-call engineer (Alice) paged; incident declared P1 |
| 08-10 14:31 | Alice scales checkout-api replicas from 3 to 8 (mitigation) |
| 08-10 14:35 | Error rate still climbing; second engineer (Bob) paged |
| 08-10 14:40 | Bob identifies slow query in new code: `SELECT * FROM order_history ... JOIN payments ...` (N+1 pattern) |
| 08-10 14:42 | Decision made to rollback to v1.8.2 |
| 08-10 14:47 | Rollback deployed; pods restarting |
| 08-10 14:52 | Connection pool recovering; error rates dropping |
| 08-10 14:58 | All metrics in green; incident resolved |
| 08-10 15:43 | Post-incident review; all-clear declared |

## Root Cause Analysis

### Primary Cause: Database Query Regression
The v1.8.3 deployment included a refactor of the order confirmation flow that introduced an N+1 query pattern:

**Code snippet:**
```java
// BEFORE (v1.8.2) - Single query with JOIN
SELECT orders.*, payments.* FROM orders 
  JOIN payments ON orders.id = payments.order_id 
  WHERE orders.user_id = ?

// AFTER (v1.8.3) - Loop with query per result (N+1)
for (Order order : userOrders) {
  Payment payment = db.query("SELECT * FROM payments WHERE order_id = ?", order.id);
}
```

At peak traffic (~2,000 orders/min), this created:
- 2,000 initial queries + 2,000 × average 5 payments-per-order = **12,000+ DB queries/min**
- Query time increased from 50ms to 800ms per user
- Connections held open much longer
- Pool saturation: 50 available connections exhausted in <5 minutes

### Secondary Factor: Missing Index
The new code queries lacked indexes:
```sql
-- Missing index on payments(order_id)
CREATE INDEX CONCURRENTLY idx_payments_order_id ON payments(order_id);
```

Without the index, PostgreSQL performed full table scans, worsening latency.

### Why Wasn't This Caught Earlier?
1. **Load testing gap**: Staging environment runs 10x lower traffic; N+1 queries not visible at low scale
2. **Code review miss**: Reviewer did not flag the query loop pattern (human error)
3. **No automated performance tests**: No CI/CD check for query count regression
4. **Default pool size adequate for prior code**: v1.8.2 handled 50 connections fine; v1.8.3 needed 150+

## Impact

### Quantified Impact
- **Duration:** 80 minutes
- **Transactions failed:** ~30,000 (out of ~100,000 attempts)
- **Error rate:** Peak 60%, average 35% during incident
- **Revenue impact:** $2.1M (estimated based on average order value)
- **Customers affected:** ~8,500 unique users
- **Customer support tickets:** 142 filed during incident, 89 during recovery

### Customer Experience
- Checkout page hung for 2-8 seconds before timeout
- Mobile users experienced worst latency due to 3G/4G network variability
- ~70% of affected users retried and eventually succeeded after incident ended

## Recovery

### Immediate Actions (0-30 min)
1. ✅ Scaled checkout-api replicas from 3 to 8 (bought time, reduced per-instance load)
2. ✅ Increased database connection pool size from 50 to 100 (temporary)
3. ✅ Identified root cause via slow query logs and code review
4. ✅ Rolled back to v1.8.2 (fully tested, known-good version)

### Validation (30-80 min)
- Metrics monitored continuously for 30 minutes post-rollback
- Smoke tests: validated checkout flow end-to-end
- Error rate dropped to <0.5% within 5 minutes of rollback completion

## Preventive Measures

### Immediate (By 08-11)
- [ ] Code review feedback loop: Document N+1 anti-patterns in PR template
- [ ] Add index: `CREATE INDEX idx_payments_order_id ON payments(order_id);`
- [ ] Revert to v1.8.2 permanently (remove v1.8.3 from deployment candidate list)

### Short-term (By 08-18)
- [ ] Automated performance test: Query count regression detection in CI/CD
  - Flag if query count increases >20% for standard user flow
  - Require explicit approval from performance team to merge
- [ ] Enhanced load testing: Staging environment scaled to 50% production traffic
- [ ] Query logging: Log all queries >100ms to separate stream for analysis

### Long-term (By 09-15)
- [ ] APM instrumentation: Full query tracing (DataDog APM or Jaeger) to catch N+1 early
- [ ] Database connection pool: Tune based on real production demand data
- [ ] ORM framework upgrade: Current framework auto-detects N+1 with warning (optional)
- [ ] On-call runbook update: Add N+1 detection steps to RB-001 (CPU troubleshooting)

## Action Items

| Item | Owner | Due Date | Priority |
|------|-------|----------|----------|
| Add index on payments(order_id) | @db-team | 08-11 | P0 |
| Update PR template with N+1 anti-patterns | @eng-lead | 08-12 | P1 |
| Implement query regression tests in CI | @platform-team | 08-18 | P1 |
| Scale staging load to 50% prod | @qa-team | 08-20 | P2 |
| Post-commit code review on v1.8.3 | @code-review-team | 08-13 | P1 |

## Lessons Learned

### What Went Well
1. **Alert system worked**: Latency and pool saturation alerts fired within 2 minutes
2. **On-call response time**: 5-minute SLA met; Alice acknowledged within 2 min
3. **Root cause found quickly**: 15 minutes from page to identification
4. **Rollback was clean**: No data corruption; recovery immediate

### What We'll Improve
1. **Load testing**: Staging should mirror production scale for regression detection
2. **Code review**: Query patterns need explicit review (not just code style)
3. **Pre-deployment checks**: Automated query count validation
4. **Monitoring**: Query latency p99 alerting (not just p95)

## Communication

### Customer Notification
- Email sent at 14:31 UTC: "We're investigating checkout delays"
- Update at 14:52 UTC: "Issue identified and being rolled back"
- Resolution at 15:43 UTC: "Checkout fully restored"
- Postmortem email at 08-12: Root cause + prevention measures

### Public Status Page
- Updated every 10 minutes during incident
- Provided real-time metrics and ETA updates
- Posted postmortem publicly on status.company.com

## Related Runbooks
- **RB-001**: Checkout API CPU Troubleshooting (mentions N+1 queries)
- **RB-002**: Connection Pool Exhaustion (connection leak diagnosis)
- **RB-005**: Safe Rollback Procedure (used during recovery)
- **RB-011**: Customer Communication (notification templates used)

---

**Postmortem Author:** @alice-sre  
**Reviewed By:** @platform-lead, @database-lead  
**Published:** 2026-08-11  
**Next Review:** 2026-09-11 (30-day check on action items)
