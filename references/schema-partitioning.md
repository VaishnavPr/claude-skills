# Table Partitioning

**Impact: HIGH** -- Partitioning improves query performance and maintenance on tables with 100M+ rows

---

## 1. Range Partitioning (Most Common)

```sql
-- Partition by time range (ideal for time-series, logs, events)
CREATE TABLE events (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    event_type TEXT NOT NULL,
    payload JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
) PARTITION BY RANGE (created_at);

-- Create monthly partitions
CREATE TABLE events_2024_01 PARTITION OF events
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
CREATE TABLE events_2024_02 PARTITION OF events
    FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');
CREATE TABLE events_2024_03 PARTITION OF events
    FOR VALUES FROM ('2024-03-01') TO ('2024-04-01');

-- Default partition catches rows that don't match any range
CREATE TABLE events_default PARTITION OF events DEFAULT;
```

## 2. List Partitioning

```sql
-- Partition by discrete values (region, status, tenant)
CREATE TABLE orders (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    region TEXT NOT NULL,
    total NUMERIC(10,2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
) PARTITION BY LIST (region);

CREATE TABLE orders_us PARTITION OF orders FOR VALUES IN ('us-east', 'us-west');
CREATE TABLE orders_eu PARTITION OF orders FOR VALUES IN ('eu-west', 'eu-central');
CREATE TABLE orders_apac PARTITION OF orders FOR VALUES IN ('ap-southeast', 'ap-northeast');
```

## 3. Hash Partitioning

```sql
-- Even distribution when no natural range/list exists
CREATE TABLE sessions (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    data JSONB
) PARTITION BY HASH (user_id);

CREATE TABLE sessions_p0 PARTITION OF sessions FOR VALUES WITH (MODULUS 4, REMAINDER 0);
CREATE TABLE sessions_p1 PARTITION OF sessions FOR VALUES WITH (MODULUS 4, REMAINDER 1);
CREATE TABLE sessions_p2 PARTITION OF sessions FOR VALUES WITH (MODULUS 4, REMAINDER 2);
CREATE TABLE sessions_p3 PARTITION OF sessions FOR VALUES WITH (MODULUS 4, REMAINDER 3);
```

## 4. Partition Pruning

```sql
-- PostgreSQL automatically skips irrelevant partitions
-- Verify with EXPLAIN:
EXPLAIN (ANALYZE)
SELECT * FROM events
WHERE created_at >= '2024-02-01' AND created_at < '2024-03-01';

-- Should show: "Scans only events_2024_02"
-- NOT: scanning all partitions

-- Ensure partition pruning is enabled (default: on)
SHOW enable_partition_pruning;
```

## 5. Indexes on Partitioned Tables

```sql
-- Indexes must be created on the parent (automatically created on each partition)
CREATE INDEX idx_events_tenant ON events(tenant_id);
CREATE INDEX idx_events_type ON events(event_type);

-- Unique indexes must include the partition key
CREATE UNIQUE INDEX idx_events_id ON events(id, created_at);
-- ❌ This fails: CREATE UNIQUE INDEX ON events(id);
-- (uniqueness can't be enforced across partitions without the partition key)
```

## 6. Partition Maintenance

```sql
-- Drop old partitions (instant, unlike DELETE)
DROP TABLE events_2023_01;

-- Detach a partition (keeps data, removes from parent)
ALTER TABLE events DETACH PARTITION events_2023_01;

-- Attach an existing table as partition
ALTER TABLE events ATTACH PARTITION events_2024_04
    FOR VALUES FROM ('2024-04-01') TO ('2024-05-01');
```

## References
- [PostgreSQL Table Partitioning](https://www.postgresql.org/docs/current/ddl-partitioning.html)
- [Partition Pruning](https://www.postgresql.org/docs/current/ddl-partitioning.html#DDL-PARTITION-PRUNING)
