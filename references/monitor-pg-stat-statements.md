# pg_stat_statements: Finding Slow Queries

**Impact: MEDIUM** -- Identifies the queries consuming the most database resources

---

## 1. Setup

```sql
-- Enable the extension (requires shared_preload_libraries restart)
-- postgresql.conf: shared_preload_libraries = 'pg_stat_statements'

CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Configure tracking
ALTER SYSTEM SET pg_stat_statements.max = 10000;
ALTER SYSTEM SET pg_stat_statements.track = 'all';  -- top | all | none
```

## 2. Top Queries by Total Time

```sql
-- Queries consuming the most total execution time
SELECT
    substring(query, 1, 80) AS short_query,
    calls,
    round(total_exec_time::numeric, 2) AS total_ms,
    round(mean_exec_time::numeric, 2) AS mean_ms,
    round((100.0 * total_exec_time / sum(total_exec_time) OVER ())::numeric, 2) AS pct_total,
    rows
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 20;
```

## 3. Slowest Individual Queries

```sql
-- Queries with highest average execution time
SELECT
    substring(query, 1, 80) AS short_query,
    calls,
    round(mean_exec_time::numeric, 2) AS mean_ms,
    round(max_exec_time::numeric, 2) AS max_ms,
    round(stddev_exec_time::numeric, 2) AS stddev_ms
FROM pg_stat_statements
WHERE calls > 10  -- Exclude one-off queries
ORDER BY mean_exec_time DESC
LIMIT 20;
```

## 4. Most Frequently Called Queries

```sql
-- High-frequency queries (potential N+1 candidates)
SELECT
    substring(query, 1, 80) AS short_query,
    calls,
    round(mean_exec_time::numeric, 4) AS mean_ms,
    rows AS total_rows,
    round(rows::numeric / calls, 2) AS rows_per_call
FROM pg_stat_statements
ORDER BY calls DESC
LIMIT 20;
```

## 5. Cache Hit Ratio per Query

```sql
SELECT
    substring(query, 1, 60) AS short_query,
    calls,
    shared_blks_hit,
    shared_blks_read,
    CASE WHEN shared_blks_hit + shared_blks_read > 0
        THEN round(100.0 * shared_blks_hit / (shared_blks_hit + shared_blks_read), 2)
        ELSE 100
    END AS cache_hit_pct
FROM pg_stat_statements
WHERE shared_blks_hit + shared_blks_read > 100
ORDER BY cache_hit_pct ASC
LIMIT 20;
-- Low cache hit % → query is reading from disk, may need index or more RAM
```

## 6. Reset Statistics

```sql
-- Reset all stats (do this after major changes to get a fresh baseline)
SELECT pg_stat_statements_reset();
```

## References
- [pg_stat_statements](https://www.postgresql.org/docs/current/pgstatstatements.html)
