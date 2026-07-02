# ClickHouse Schema Design

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 2)

---

## 1. Table Engine Selection

### 1.1 ReplicatedMergeTree (Most Common)

```sql
CREATE TABLE connections_table_local ON CLUSTER '{cluster}'
(
    date_time DateTime,
    customer_id String,
    asset_id UUID,
    process_name String,
    port UInt16,
    conn_count UInt32
)
ENGINE = ReplicatedMergeTree
PRIMARY KEY customer_id
ORDER BY (customer_id, asset_id, date_time);
```

**Use for:** Production tables needing replication and high availability.

### 1.2 Distributed Table (Query Layer)

```sql
CREATE TABLE connections_table ON CLUSTER '{cluster}'
AS connections_table_local
ENGINE = Distributed(
    '{cluster}',              -- cluster name
    ailabeling,               -- database
    connections_table_local,  -- local table
    rand()                    -- sharding key
);
```

**Use for:** Query abstraction over sharded data. Always pair with ReplicatedMergeTree.

### 1.3 MergeTree (Non-Replicated)

```sql
ENGINE = MergeTree
ORDER BY (customer_id, date_time)
```

**Use for:** Development, testing, or single-node deployments.

---

## 2. Primary Key Design

### 2.1 The 2-3 Column Rule

```sql
-- GOOD: 2 columns
PRIMARY KEY customer_id
ORDER BY (customer_id, asset_id, date_time)

-- ACCEPTABLE: 3 columns
PRIMARY KEY (customer_id, asset_id)
ORDER BY (customer_id, asset_id, date_time, rank)

-- BAD: Too many columns (slows writes)
PRIMARY KEY (customer_id, asset_id, date_time, process_name, port)
```

**Why:** Primary key determines data file organization. More columns = slower inserts.

### 2.2 PRIMARY KEY vs ORDER BY

```sql
-- PRIMARY KEY: Subset of ORDER BY (for index)
PRIMARY KEY customer_id

-- ORDER BY: Full sorting specification
ORDER BY (customer_id, asset_id, date_time)
```

**Relationship:** `PRIMARY KEY` must be a prefix of `ORDER BY`.

---

## 3. Partitioning Strategy

### 3.1 Date-Based Partitioning

```sql
CREATE TABLE agentless_connection_local ON CLUSTER '{cluster}'
(
    customer_id String,
    date_time DateTime,
    ...
)
ENGINE = ReplicatedMergeTree
PARTITION BY toYYYYMMDD(date_time)  -- Daily partitions
ORDER BY (customer_id, date_time)
TTL date_time + INTERVAL 30 DAY;    -- Auto-delete old data
```

**Benefits:**
- Fast partition dropping for TTL
- Efficient queries with date filters
- Easier backup/restore of date ranges

### 3.2 No Partitioning

```sql
-- Omit PARTITION BY for small tables
ENGINE = ReplicatedMergeTree
ORDER BY (customer_id, asset_id)
```

**Use when:** Table < 100M rows, no time-based cleanup needed.

---

## 4. TTL Configuration

### 4.1 Row-Level TTL

```sql
TTL date_time + INTERVAL 30 DAY
```

**Use for:** Automatic data expiration (logs, temporary data).

### 4.2 System Tables TTL

```yaml
tableRetention:
  query_log:
    database: system
    ttlDays: 30
  metric_log:
    database: system
    ttlDays: 30
```

---

## 5. Data Types

### 5.1 String vs FixedString

```sql
-- Variable length (most common)
customer_id String

-- Fixed length (rare, only if all values same size)
country_code FixedString(2)  -- 'US', 'UK', etc.
```

### 5.2 LowCardinality Optimization

```sql
-- High cardinality (many unique values)
user_id String

-- Low cardinality (few unique values) - 10-30% storage savings
status LowCardinality(String)  -- 'active', 'inactive', 'pending'
```

### 5.3 Nullable vs NOT NULL

```sql
-- Avoid Nullable when possible (performance overhead)
process_full_path String DEFAULT ''

-- Use Nullable only when truly needed
process_full_path Nullable(String)
```

**Impact:** Nullable columns require extra storage byte and slower queries.

---

## 6. Index Types

### 6.1 minmax Index (Date Ranges)

```sql
ALTER TABLE agentless_connection_local
ADD INDEX idx_date_time (date_time) TYPE minmax GRANULARITY 1;
```

**Use for:** Date/time columns, numeric ranges.

### 6.2 set Index (IN queries)

```sql
ALTER TABLE connections_table_local
ADD INDEX idx_customer (customer_id) TYPE set(100) GRANULARITY 1;
```

**Use for:** `WHERE customer_id IN (...)` queries.

### 6.3 bloom_filter Index (String Searches)

```sql
ALTER TABLE logs
ADD INDEX idx_message (message) TYPE ngrambf_v1(4, 1024, 3, 0) GRANULARITY 1;
```

**Use for:** LIKE queries, substring searches.

---

## 7. Denormalization Pattern

### OLTP (Normalized - Avoid in ClickHouse)

```sql
-- Users table
CREATE TABLE users (user_id UUID, name String);

-- Events table (requires JOIN)
CREATE TABLE events (event_id UUID, user_id UUID, timestamp DateTime);
```

### OLAP (Denormalized - Preferred)

```sql
-- Single table with all needed data
CREATE TABLE events_denorm (
    event_id UUID,
    user_id UUID,
    user_name String,        -- Denormalized from users
    user_email String,       -- Denormalized from users
    timestamp DateTime,
    event_type String
);
```

**Why:** Avoids expensive JOINs, optimized for analytical queries.

---

## 8. Compression

### Automatic Compression

ClickHouse automatically compresses data (LZ4 by default, 5-10x ratio).

### Custom Compression

```sql
CREATE TABLE compressed (
    data String CODEC(ZSTD(3))  -- Slower, better compression
)
```

| Codec | Speed | Ratio | Use Case |
|-------|-------|-------|----------|
| LZ4 | Fast | Good | Default |
| ZSTD | Slow | Better | Archive data |
| Delta | - | - | Time-series |

---

## 9. Schema Migration Pattern

```sql
-- 1. Create new table with new schema
CREATE TABLE table_v2 ON CLUSTER '{cluster}' ...

-- 2. Copy data
INSERT INTO table_v2 SELECT * FROM table_v1;

-- 3. Rename tables
RENAME TABLE table_v1 TO table_v1_old, table_v2 TO table_v1
    ON CLUSTER '{cluster}';

-- 4. Drop old table after validation
DROP TABLE table_v1_old ON CLUSTER '{cluster}';
```

---

## 10. References

- [ClickHouse Schema Design](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree)
- Base Platform: `etp-argocd-apps/clickhouse/values.yaml`
- AIP Schema: `aip-ail-datafetcher/specs/clickhouse-sql/`
