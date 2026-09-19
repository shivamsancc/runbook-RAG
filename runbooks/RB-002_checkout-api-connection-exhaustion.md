# RB-002: Checkout API - Connection Pool Exhaustion

## Overview
Covers "too many connections" errors and connection pool saturation on checkout-api.

## Symptoms
- Error messages: `Too many connections` or `Connection pool exhausted`
- Alert: `checkout_api_conn_pool_saturation`
- Increased latency on database queries
- New requests timeout waiting for available connection

## Quick Diagnosis (5 min)
1. Check connection pool metrics:
   ```
   curl http://checkout-api:8081/metrics | grep db_pool
   ```
2. Query active connections:
   ```
   psql -h postgres.prod -c "SELECT count(*) FROM pg_stat_activity WHERE datname='checkout';"
   ```
3. Expected: <50 active. If >80, pool is saturated.

## Common Causes
1. **Slow downstream service** - Inventory or payments API hanging, holding DB connections open
2. **Unfinished transactions** - Open TX not being committed/rolled back (connection leak)
3. **Pool misconfiguration** - `db.pool.size` too low for current traffic
4. **Database query timeout** - Long-running queries blocking new connections

## Resolution Steps
### Step 1: Immediate mitigation
- Increase pool size temporarily:
  ```
  kubectl set env deployment/checkout-api DB_POOL_SIZE=100 -n production
  ```
  (Standard: 50, max safe: 150)

### Step 2: Identify root cause
- Check logs for long-running queries:
  ```
  psql -h postgres.prod -c "SELECT query, query_start FROM pg_stat_activity WHERE query_start < now() - INTERVAL '10 seconds';"
  ```
- Monitor downstream service latencies (inventory-api, payments-api response times)

### Step 3: Fix
- If slow downstream: contact team, may need timeout tuning
- If leaked connections: code review for missing `close()` calls
- If legitimate high load: adjust pool size permanently in config

## Related Runbooks
- See RB-012 for the Aug-10-2026 incident where this cascaded

## Escalation
If connections still exhausted after pool increase, page on-call. Database may be down or under attack.
