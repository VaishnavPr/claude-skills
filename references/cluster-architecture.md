# ClickHouse Cluster Architecture & Design

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 2)

---

## 1. Cluster Topologies

### 1.1 Sharding Strategy

| Aspect | Description |
|--------|-------------|
| **Shards** | Independent data partitions for horizontal scaling |
| **Default** | 2 shards in base platform |
| **When to add** | Data volume > 1TB per shard, query parallelism needs |
| **Sharding key** | `rand()` for even distribution, `customer_id` for data locality |

**Rule of thumb**: Start with 2 shards, add more when single-shard queries exceed 10s.

### 1.2 Replication Strategy

| Aspect | Description |
|--------|-------------|
| **Replicas** | Copies of each shard for HA |
| **Minimum** | 2 replicas for production |
| **Placement** | Different availability zones |

### 1.3 Cluster Profiles

#### Small Cluster (Development/Testing)
```yaml
shardsCount: 1
replicasCount: 1
resources:
  limits:
    cpu: "2"
    memory: 16Gi
volumes:
  dataSize: 100Gi
```
**Use case**: Development, QA, small datasets (<100GB)

#### Medium Cluster (Production - AI Labeling)
```yaml
shardsCount: 2
replicasCount: 2
resources:
  limits:
    cpu: "4"
    memory: 32Gi
volumes:
  dataSize: 8Ti
```
**Use case**: Real-time analytics, moderate write load

#### Large Cluster (Production - Reports)
```yaml
shardsCount: 10
replicasCount: 2
resources:
  limits:
    cpu: "45"
    memory: 120Gi
volumes:
  dataSize: 10Ti
```
**Use case**: High-throughput analytics, massive datasets (100TB+)

---

## 2. ClickHouse Keeper Configuration

| Setting | Development | Production |
|---------|-------------|------------|
| Replicas | 1 | 3 |
| CPU | 1 | 2 |
| Memory | 4Gi | 8Gi |
| Storage | 10Gi | 50Gi SSD |

**Anti-affinity**: Spread Keeper pods across nodes:
```yaml
affinity:
  podAntiAffinity:
    preferredDuringSchedulingIgnoredDuringExecution:
      - weight: 100
        podAffinityTerm:
          topologyKey: kubernetes.io/hostname
```

---

## 3. Node Affinity Patterns

### Production: Dedicated ClickHouse Nodes
```yaml
affinity:
  nodeAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:
      nodeSelectorTerms:
        - matchExpressions:
          - key: lke.linode.com/clickhouse
            operator: In
            values: ["true"]
tolerations:
  - key: clickhouse
    value: "true"
    operator: Equal
    effect: NoSchedule
```

### Development: Shared Workload Nodes
```yaml
affinity:
  nodeAffinity:
    preferredDuringSchedulingIgnoredDuringExecution:
      - weight: 1
        preference:
          matchExpressions:
            - key: lke.linode.com/workload
              operator: In
              values: ["true"]
```

---

## 4. Capacity Planning

### Formulas

**CPU**: 1 CPU per 10 concurrent queries (baseline)

**Memory**:
```
max_memory_usage × concurrent_queries + 8Gi OS overhead
```

**Storage**:
```
raw_data_size / compression_ratio × replication_factor × 1.5 growth
```

**Compression ratio**: Typically 5-10x for columnar data

### Example Calculation

For 1TB daily ingestion, 30-day retention, RF=2:
```
Storage = 1TB × 30 days / 7 (compression) × 2 (replicas) × 1.5 (growth)
        = 12.8TB per shard
```

---

## 5. Sizing Matrix

| Environment | Shards | Replicas | CPU | Memory | Storage | Use Case |
|-------------|--------|----------|-----|--------|---------|----------|
| Dev | 1-2 | 1 | 2 | 16Gi | 100Gi-500Gi | Development |
| Staging | 2 | 2 | 8 | 32Gi | 500Gi-1Ti | Pre-production |
| Prod (small) | 2 | 2 | 16 | 64Gi | 1-3Ti | Low-medium load |
| Prod (medium) | 5 | 2 | 32 | 120Gi | 5Ti | Medium-high load |
| Prod (large) | 10 | 2 | 45 | 120Gi | 10Ti | High throughput |

---

## 6. Multi-Datacenter Patterns

### Active-Passive (Current)
- Primary DC handles all writes
- Passive DC syncs via S3 export/import
- Discovery service manages failover

### Active-Active (Future)
- Both DCs accept writes
- Conflict resolution via last-write-wins
- Requires careful schema design

---

## 7. References

- [Altinity ClickHouse Operator](https://github.com/Altinity/clickhouse-operator)
- [ClickHouse Production Guide](https://clickhouse.com/docs/use-cases/observability/clickstack/production)
- Base Platform: `etp-argocd-apps/clickhouse/values.yaml`
