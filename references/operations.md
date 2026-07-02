# ClickHouse Operations & Maintenance

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 2)

---

## 1. Table Optimization

### 1.1 Manual Optimization

```sql
OPTIMIZE TABLE etp_reports.dns_events ON CLUSTER '{cluster}'
PARTITION ID '20250101'
FINAL;
```

**When to use:**
- After bulk deletes or updates
- Too many parts (>1000 per partition)
- Query performance degradation

### 1.2 Automated Optimization (Argo CronWorkflow)

```yaml
apiVersion: argoproj.io/v1alpha1
kind: CronWorkflow
metadata:
  name: clickhouse-optimize-workflow
spec:
  schedule: "0 0/2 * * *"  # Every 2 hours
  workflowSpec:
    templates:
      - name: clickhouse-optimize-template
        script:
          command: [bash, -ec]
          args:
            - |
              clickhouse-client \
                --distributed_ddl_task_timeout=600 \
                --receive_timeout=600 \
                -q "OPTIMIZE TABLE ${DATABASE}.${TABLE} ON CLUSTER '{cluster}' PARTITION ID '${PARTITION}' FINAL;"
```

### 1.3 Monitoring Distributed DDL

```sql
-- Check optimization status
SELECT entry, status, query_create_time, query_finish_time, exception_text
FROM clusterAllReplicas('{cluster}', 'system.distributed_ddl_queue')
WHERE query ILIKE '%OPTIMIZE TABLE%'
ORDER BY query_create_time DESC;
```

---

## 2. Parts Management

### 2.1 Check Parts Count

```sql
-- Parts per partition
SELECT
    table,
    partition_id,
    count() AS parts_count
FROM clusterAllReplicas('{cluster}', 'system.parts')
WHERE active = 1
GROUP BY table, partition_id
HAVING parts_count > 100
ORDER BY parts_count DESC;
```

**Alert threshold:** >1000 parts per partition.

### 2.2 Merge Configuration

```yaml
globalSettings:
  - name: max_bytes_to_merge_at_max_space_in_pool
    value: 161061273600  # 150GB
```

---

## 3. Backup & Restore

### 3.1 Backup Configuration (Production)

```yaml
clickHouseBackupServer:
  enabled: true
  settings:
    general:
      backupsToKeepLocal: -1   # Keep all local
      backupsToKeepRemote: 1   # Keep 1 remote
    storage:
      s3:
        bucketName: reports-be-prod-us-iad-clickhouse-backup
        region: us-iad-2
        path: backup/shard-{shard}
        compressionFormat: tar
        compressionLevel: 1
```

### 3.2 Backup Jobs

```yaml
jobs:
  daily-backup:
    action: backup
    enabled: true
    schedule: "0 3 * * *"  # 3 AM daily
    type: tables
    tables:
      - etp_reports.dns_events
      - etp_reports.proxy_export
  cleanup:
    action: cleanup
    enabled: true
    schedule: "0 2 * * *"
    type: full
  delete-old:
    action: delete
    enabled: true
    schedule: "0 4 * * *"
    olderThanDays: 7
```

---

## 4. Cross-Datacenter Sync

### 4.1 S3-Based Sync Pattern

```bash
# Active DC: Export to S3
INSERT INTO FUNCTION s3(
  'https://${BUCKET}.${ENDPOINT}/sync/${TABLE}.csv.gz',
  '${ACCESS_KEY}', '${SECRET_KEY}', 'CSVWithNames'
)
SETTINGS s3_truncate_on_insert = 1
SELECT * FROM etp_reports.customer_policy_information FINAL;

# Passive DC: Import from S3
INSERT INTO etp_reports.customer_policy_information
SELECT * FROM s3(
  'https://${BUCKET}.${ENDPOINT}/sync/${TABLE}.csv.gz',
  '${ACCESS_KEY}', '${SECRET_KEY}', 'CSVWithNames'
)
SETTINGS insert_deduplicate = 0;
```

**Frequency:** Every 3 minutes (CronWorkflow).

---

## 5. Log Management

### 5.1 Log Retention

```yaml
logging:
  level: information
  size: "500M"
  count: "15"
```

**Total log size:** 500M x 15 = 7.5GB per node.

### 5.2 Session Log Configuration

```yaml
sessionLog:
  flushIntervalMs: "7500"
  maxSizeRows: "1048576"
  ttlDays: "7"      # Dev/staging
  # ttlDays: "30"   # Production
```

---

## 6. Monitoring Queries

### 6.1 Query Performance

```sql
-- Top 10 slowest queries
SELECT
    query_duration_ms,
    query,
    user,
    query_start_time
FROM system.query_log
WHERE type = 'QueryFinish'
ORDER BY query_duration_ms DESC
LIMIT 10;
```

### 6.2 Memory Usage

```sql
-- Queries by memory usage
SELECT
    user,
    query,
    memory_usage,
    peak_memory_usage
FROM system.query_log
WHERE event_date = today()
ORDER BY peak_memory_usage DESC
LIMIT 10;
```

### 6.3 Active Queries

```sql
-- Currently running queries
SELECT
    query_id,
    user,
    elapsed,
    query
FROM system.processes
WHERE is_cancelled = 0;
```

---

## 7. Configuration Changes

### Requires StatefulSet Restart:
- TLS settings
- Port changes
- Memory limits
- Profile changes

### Hot-Reload Possible:
- User grants (via SQL)
- Table creation/modification
- INSERT/SELECT queries

### Restart Trigger (Argo Events)

```yaml
events:
  eventBusName: argo-events-default-bus
  restartJob:
    intervals: 5
    statefulSetTimeout: 600
    restartTimeout: 600
```

---

## 8. Upgrade Procedures

### 8.1 In-Place Upgrade

1. Stop ClickHouse operator reconciliation
2. Update image tag in values.yaml
3. Perform rolling restart (one replica at a time)
4. Verify cluster health
5. Resume operator reconciliation

### 8.2 Rolling Upgrade (Zero Downtime)

1. Upgrade one replica per shard
2. Wait for sync (check `system.replicas`)
3. Upgrade next replica
4. Repeat until all upgraded

---

## 9. Troubleshooting

### Common Issues

| Symptom | Cause | Solution |
|---------|-------|----------|
| Too many parts | Frequent small inserts | Batch inserts, async_insert |
| Slow queries | Large JOINs, wrong ORDER BY | Denormalize, optimize PK |
| Out of memory | Large sorts in memory | Increase external sort limits |
| Replication lag | Heavy writes, slow network | Reduce writes, check network |

### Health Check Commands

```bash
# Cluster health
curl -s "http://localhost:8123/?query=SELECT%20*%20FROM%20system.clusters"

# Replication status
curl -s "http://localhost:8123/?query=SELECT%20*%20FROM%20system.replicas"

# Parts count
curl -s "http://localhost:8123/?query=SELECT%20count()%20FROM%20system.parts%20WHERE%20active=1"
```

---

## 10. References

- [ClickHouse Operations Guide](https://clickhouse.com/docs/en/operations)
- Base Platform: `etp-argocd-apps/clickhouse/values.yaml`
- Workflows: `etp-reports-spark-jobs/workflows/`
