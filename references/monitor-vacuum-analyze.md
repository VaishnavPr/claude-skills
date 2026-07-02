# VACUUM and ANALYZE Tuning

**Impact: MEDIUM** -- Proper autovacuum prevents table bloat, transaction ID wraparound, and stale query plans

---

## 1. Why VACUUM Matters

```
PostgreSQL's MVCC creates dead tuples on UPDATE/DELETE.
VACUUM reclaims space from dead tuples and prevents:
1. Table bloat (wasted disk space, slower seq scans)
2. Index bloat (dead index entries slow down index scans)
3. Transaction ID wraparound (forces emergency VACUUM that freezes the database)
```

## 2. Autovacuum Configuration

```sql
-- Check current autovacuum settings
SELECT name, setting, short_desc
FROM pg_settings
WHERE name LIKE 'autovacuum%';

-- Key settings to tune:
ALTER SYSTEM SET autovacuum_vacuum_cost_delay = '2ms';     -- Default: 2ms (lower = faster)
ALTER SYSTEM SET autovacuum_vacuum_cost_limit = 1000;      -- Default: -1 (uses vacuum_cost_limit=200)
ALTER SYSTEM SET autovacuum_max_workers = 5;               -- Default: 3

-- Per-table tuning for high-write tables:
ALTER TABLE events SET (
    autovacuum_vacuum_threshold = 1000,          -- Min dead tuples before vacuum
    autovacuum_vacuum_scale_factor = 0.01,       -- 1% of table (default: 20%)
    autovacuum_analyze_threshold = 500,
    autovacuum_analyze_scale_factor = 0.005
);
```

## 3. Detecting Bloat

```sql
-- Check dead tuple counts per table
SELECT schemaname, relname,
       n_live_tup, n_dead_tup,
       round(100.0 * n_dead_tup / NULLIF(n_live_tup + n_dead_tup, 0), 1) AS dead_pct,
       last_vacuum, last_autovacuum, last_analyze, last_autoanalyze
FROM pg_stat_user_tables
WHERE n_dead_tup > 1000
ORDER BY n_dead_tup DESC;

-- Check table size vs estimated live data size (bloat indicator)
SELECT
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname || '.' || tablename)) AS total_size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname || '.' || tablename) DESC
LIMIT 20;
```

## 4. Manual VACUUM Operations

```sql
-- Standard VACUUM: reclaims space for reuse (doesn't shrink file)
VACUUM orders;

-- VACUUM ANALYZE: reclaim space + update statistics
VACUUM ANALYZE orders;

-- VACUUM FULL: rewrites entire table, reclaims disk space
-- ⚠️ Requires ACCESS EXCLUSIVE lock — blocks all queries!
-- Only use during maintenance windows
VACUUM FULL orders;

-- VACUUM VERBOSE: show detailed progress
VACUUM VERBOSE orders;
```

## 5. ANALYZE for Query Planner

```sql
-- Update table statistics for the query planner
ANALYZE orders;

-- Analyze specific columns (faster for wide tables)
ANALYZE orders (customer_id, status, created_at);

-- When to manually ANALYZE:
-- After bulk INSERT/UPDATE/DELETE
-- After CREATE INDEX
-- When EXPLAIN shows bad row estimates
```

## 6. Monitoring Autovacuum Progress

```sql
-- Check running autovacuum processes
SELECT pid, datname, relid::regclass, phase,
       heap_blks_total, heap_blks_scanned, heap_blks_vacuumed
FROM pg_stat_progress_vacuum;

-- Check transaction ID age (wraparound risk)
SELECT datname,
       age(datfrozenxid) AS xid_age,
       current_setting('autovacuum_freeze_max_age')::bigint AS freeze_max
FROM pg_database
ORDER BY age(datfrozenxid) DESC;
-- If xid_age approaches freeze_max (200M by default): VACUUM FREEZE urgently needed
```

## References
- [PostgreSQL VACUUM](https://www.postgresql.org/docs/current/sql-vacuum.html)
- [Routine Vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html)
- [ANALYZE](https://www.postgresql.org/docs/current/sql-analyze.html)
