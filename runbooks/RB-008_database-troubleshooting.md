# RB-008: Database Troubleshooting & Maintenance

## Overview
General PostgreSQL database troubleshooting for production systems.

## Common Issues & Quick Checks

### High Query Latency
1. Check slow query log:
   ```
   psql -h postgres.prod -c "SELECT query, mean_exec_time FROM pg_stat_statements WHERE mean_exec_time > 1000 ORDER BY mean_exec_time DESC LIMIT 10;"
   ```
2. Check table bloat:
   ```
   psql -h postgres.prod -c "SELECT schemaname, tablename, round(100 * pg_relation_size(schemaname||'.'||tablename) / pg_total_relation_size(schemaname||'.'||tablename)) AS ratio FROM pg_tables WHERE schemaname NOT IN ('pg_catalog', 'information_schema') ORDER BY ratio DESC;"
   ```
3. Consider: missing indexes, query plan changes, or stats out of date

### Connection Pool Issues
- See individual API runbooks (RB-002, RB-004 for checkout/payments)
- Database-level connection limit: `SELECT current_setting('max_connections');`
- Increase if safe: `ALTER SYSTEM SET max_connections = 500;` then `SELECT pg_reload_conf();`

### Replication Lag
- Check streaming replication status:
  ```
  psql -h postgres.prod -c "SELECT slot_name, restart_lsn, confirmed_flush_lsn FROM pg_replication_slots;"
  ```
- If lag > 10MB, investigate network or replica resource constraints

### Disk Space
```
psql -h postgres.prod -c "SELECT pg_database.datname, pg_size_pretty(pg_database_size(pg_database.datname)) FROM pg_database;"
```
- Alert if >80% capacity. Plan upgrade or data archival.

## Maintenance Tasks

### Weekly: Vacuum and Analyze
```
psql -h postgres.prod -c "VACUUM ANALYZE;" 
```
(Happens automatically, but manual run recommended on high-change tables)

### Monthly: Index Maintenance
```
psql -h postgres.prod -c "REINDEX INDEX CONCURRENTLY index_name;"
```

### Quarterly: Full Table Rewrite
```
CLUSTER table_name USING index_name;
```

## Escalation
- Page on-call if replication lag > 30MB
- Page on-call if disk usage > 90%
- Contact database team for schema changes or major performance tuning

## Related
- RB-002, RB-004: API-specific connection pool issues
- RB-001, RB-003: CPU issues (may be DB-related)
