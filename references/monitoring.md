# ClickHouse Monitoring & Observability

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 2), MONITORING-ARCHITECTURE-SPEC.md

---

## 1. Key Metrics to Monitor

### 1.1 Query Performance

```sql
-- Query latency percentiles
SELECT
    quantile(0.5)(query_duration_ms) AS p50,
    quantile(0.95)(query_duration_ms) AS p95,
    quantile(0.99)(query_duration_ms) AS p99
FROM system.query_log
WHERE event_date = today() AND type = 'QueryFinish';
```

**Alert:** p99 > 5000ms (5 seconds)

### 1.2 Parts Count

```sql
SELECT
    table,
    count() AS total_parts
FROM system.parts
WHERE active = 1
GROUP BY table
HAVING total_parts > 1000;
```

**Alert:** >1000 parts per table

### 1.3 Replication Lag

```sql
SELECT
    database,
    table,
    absolute_delay,
    queue_size
FROM system.replicas
WHERE absolute_delay > 60 OR queue_size > 100;
```

**Alert:** absolute_delay > 60 seconds

### 1.4 Disk Usage

```sql
SELECT
    name,
    path,
    formatReadableSize(free_space) AS free,
    formatReadableSize(total_space) AS total,
    round(100 * free_space / total_space, 2) AS free_percent
FROM system.disks;
```

**Alert:** free_percent < 20%

### 1.5 Memory Usage

```sql
SELECT
    formatReadableSize(value) AS memory_usage
FROM system.metrics
WHERE metric = 'MemoryTracking';
```

---

## 2. Grafana Integration

### 2.1 User Configuration

```yaml
grafana-datasource:
  ip:
    - "10.0.0.1/8"
    - "127.0.0.1"
  profile: readonly
  namespacedSecret: true
```

### 2.2 Datasource Setup

- **Protocol:** HTTPS
- **Port:** 8443
- **Database:** system (for monitoring)
- **User:** grafana-datasource
- **Password:** From secret

---

## 3. Sample Dashboard Panels

### 3.1 Query Throughput

```sql
SELECT
    toStartOfMinute(event_time) AS time,
    count() AS queries_per_minute
FROM system.query_log
WHERE event_date = today()
GROUP BY time
ORDER BY time;
```

### 3.2 Error Rate

```sql
SELECT
    toStartOfMinute(event_time) AS time,
    countIf(exception != '') AS errors_per_minute
FROM system.query_log
WHERE event_date = today()
GROUP BY time
ORDER BY time;
```

### 3.3 Inserted Rows

```sql
SELECT
    toStartOfMinute(event_time) AS time,
    sum(read_rows) AS rows_per_minute
FROM system.query_log
WHERE type = 'QueryFinish' AND query LIKE 'INSERT%'
GROUP BY time
ORDER BY time;
```

---

## 4. System Tables Reference

### 4.1 system.metrics (Current State)
- `Query` - Active queries
- `Merge` - Active merges
- `MemoryTracking` - Current memory usage
- `BackgroundPoolTask` - Background tasks

### 4.2 system.events (Counters)
- `Query` - Total queries executed
- `InsertedRows` - Total rows inserted
- `MergedRows` - Total rows merged

### 4.3 system.parts (Data Parts)
- `database`, `table`, `partition_id`
- `rows`, `bytes_on_disk`
- `modification_time`

### 4.4 system.replicas (Replication)
- `database`, `table`
- `is_leader`, `is_readonly`
- `absolute_delay`, `queue_size`

### 4.5 system.query_log (Query History)
- `query`, `query_id`, `user`
- `query_duration_ms`, `read_rows`
- `memory_usage`, `peak_memory_usage`
- `exception`, `exception_code`

### 4.6 system.distributed_ddl_queue
- `entry`, `status`, `query`
- `query_create_time`, `query_finish_time`
- `exception_code`, `exception_text`

---

## 5. Prometheus Metrics

### 5.1 Exporter Configuration

```yaml
metrics:
  port: 7000
  scheme: http
  scrape: true
  url: /metrics
```

### 5.2 Key Prometheus Metrics

| Metric | Description |
|--------|-------------|
| `clickhouse_query_duration_seconds` | Query latency |
| `clickhouse_parts_count` | Parts per table |
| `clickhouse_memory_bytes` | Memory usage |
| `clickhouse_replication_queue_size` | Replication lag |

---

## 6. Alert Rules

### 6.1 PrometheusRule Example

```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: clickhouse-alerts
spec:
  groups:
    - name: clickhouse
      rules:
        - alert: ClickHouseHighQueryLatency
          expr: histogram_quantile(0.99, clickhouse_query_duration_seconds) > 5
          for: 5m
          labels:
            severity: warning
          annotations:
            summary: "ClickHouse p99 latency > 5s"

        - alert: ClickHouseTooManyParts
          expr: clickhouse_parts_count > 1000
          for: 10m
          labels:
            severity: warning
          annotations:
            summary: "ClickHouse table has >1000 parts"

        - alert: ClickHouseReplicationLag
          expr: clickhouse_replication_delay_seconds > 60
          for: 5m
          labels:
            severity: critical
          annotations:
            summary: "ClickHouse replication lag > 60s"

        - alert: ClickHouseDiskUsage
          expr: clickhouse_disk_free_bytes / clickhouse_disk_total_bytes < 0.2
          for: 15m
          labels:
            severity: warning
          annotations:
            summary: "ClickHouse disk usage > 80%"
```

---

## 7. Logging

### 7.1 Log Levels

| Level | Use Case |
|-------|----------|
| `trace` | Debugging only |
| `debug` | Development |
| `information` | Production (default) |
| `warning` | Reduced logging |
| `error` | Minimal logging |

### 7.2 Log Retention

```yaml
tableRetention:
  query_log:
    database: system
    ttlDays: 30
  metric_log:
    database: system
    ttlDays: 30
  trace_log:
    database: system
    ttlDays: 30
```

---

## 8. Health Checks

### 8.1 Liveness Probe

```yaml
livenessProbe:
  httpGet:
    path: /ping
    port: 8123
  initialDelaySeconds: 30
  periodSeconds: 10
```

### 8.2 Readiness Probe

```yaml
readinessProbe:
  httpGet:
    path: /ping
    port: 8123
  initialDelaySeconds: 5
  periodSeconds: 5
```

---

## 9. Dashboards (Tier 1)

| Dashboard | Content |
|-----------|---------|
| ClickHouse Overview | Cluster health, query rate, memory |
| ClickHouse Performance | Latency percentiles, slow queries |
| ClickHouse Replication | Lag, queue size, sync status |
| ClickHouse Resources | CPU, memory, disk usage |

---

## 10. References

- Base Platform: `etp-argocd-apps/clickhouse/values.yaml`
- Monitoring: `etp-argocd-apps/kube-prometheus/`
- [ClickHouse Monitoring](https://clickhouse.com/docs/en/operations/monitoring)
