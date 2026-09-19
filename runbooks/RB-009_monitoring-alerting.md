# RB-009: Monitoring, Alerting & Dashboards

## Overview
Setup and troubleshooting of monitoring infrastructure for all services.

## Alert Channels
- **Critical (P1)**: PagerDuty + SMS + Slack #incident-alerts
- **Warning (P2)**: Slack #ops-warnings
- **Info**: Datadog dashboard only

## Key Metrics to Monitor

### Per-API Metrics (checkout, payments, inventory)
```
{service}_http_requests_total         # Request count, tagged by status code
{service}_http_latency_p95            # 95th percentile response time
{service}_db_connections              # Active database connections
{service}_cache_hit_rate              # Cache effectiveness
{service}_cpu_utilization             # CPU %
{service}_memory_utilization          # Memory %
```

### Database Metrics
```
pg_stat_activity_count                # Active connections
pg_replication_lag_bytes              # Streaming replication lag
pg_database_size                      # Disk space used
pg_slow_queries_total                 # Queries > 1s
```

## Alert Thresholds
| Metric | Warning | Critical |
|--------|---------|----------|
| HTTP Error Rate | 1% | 5% |
| P95 Latency | 500ms | 2s |
| CPU Usage | 70% | 85% |
| DB Connections | 60% pool | 90% pool |
| Replication Lag | 10MB | 100MB |

## Configuring a New Alert

1. Define in AlertManager config:
   ```yaml
   - alert: CustomHighLatency
     expr: checkout_api_http_latency_p95 > 1000
     for: 5m
     labels:
       severity: warning
       team: platform
     annotations:
       summary: "Checkout API latency high"
       runbook: "RB-001"
   ```

2. Reload:
   ```
   kubectl rollout restart deployment/alertmanager -n monitoring
   ```

3. Test:
   ```
   curl -X POST http://alertmanager:9093/api/v1/alerts \
     -d @alert-test.json
   ```

## Dashboards

### Executive Dashboard
- Request volume (all services combined)
- P95 latency trend (weekly)
- Error rate by service
- System uptime %

### Ops Dashboard
- Per-API request breakdown
- Database connection pool usage
- Cache hit rates
- Slow query log preview

### On-Call Dashboard
- Active incidents
- Recent deployments
- CPU/Memory/Disk by service
- Replication lag

Access: `http://datadog.prod/dashboards` (Datadog org login)

## Common Issues

### Alert Not Firing
1. Verify metric being collected: `curl http://prometheus:9090/api/v1/query?query={metric_name}`
2. Check alert rule syntax in AlertManager config
3. Verify alert routing rules (labels/tags matching)

### Too Many Alerts (Alert Fatigue)
- Increase thresholds or `for:` duration
- Add conditions to suppress during known maintenance windows
- Consider deduplication: route similar alerts to single ticket

## Escalation
Contact Observability team if:
- Prometheus is down
- Datadog API errors
- Need new custom metrics instrumented

## Related
- RB-010: On-call procedures (escalation)
- RB-001-007: Individual service runbooks (cited in alert annotations)
