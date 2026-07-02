# Missing Index Detection

**Impact: CRITICAL** -- Adding indexes on WHERE/JOIN columns can improve query performance 100-1000x

---

## 1. Identifying Missing Indexes

Show how to detect missing indexes using pg_stat_user_tables (seq_scan vs idx_scan ratio):

```sql
-- Find tables with high sequential scan counts
SELECT schemaname, relname, seq_scan, idx_scan,
       seq_scan - idx_scan AS too_much_seq,
       pg_size_pretty(pg_relation_size(relid)) AS table_size
FROM pg_stat_user_tables
WHERE seq_scan > idx_scan
  AND pg_relation_size(relid) > 100000
ORDER BY too_much_seq DESC;
```

## 2. Common Anti-Pattern: Missing WHERE Column Index

Incorrect:
```sql
-- Slow: full table scan on 10M rows
SELECT * FROM orders WHERE customer_id = 'abc-123';
-- No index on customer_id → sequential scan
```

Correct:
```sql
-- Create the missing index
CREATE INDEX idx_orders_customer_id ON orders(customer_id);

-- Now uses index scan: 0.1ms instead of 2000ms
SELECT * FROM orders WHERE customer_id = 'abc-123';
```

## 3. Missing JOIN Column Index

Incorrect:
```sql
-- Slow: nested loop with sequential scan on large table
SELECT o.id, c.name
FROM orders o
JOIN customers c ON c.id = o.customer_id;
-- No index on orders.customer_id
```

Correct:
```sql
CREATE INDEX idx_orders_customer_id ON orders(customer_id);

-- Hash join or merge join now possible
SELECT o.id, c.name
FROM orders o
JOIN customers c ON c.id = o.customer_id;
```

## 4. Creating Indexes Safely in Production

```sql
-- Always use CONCURRENTLY in production to avoid locking
CREATE INDEX CONCURRENTLY idx_orders_customer_id ON orders(customer_id);

-- Verify the index is valid (CONCURRENTLY can fail silently)
SELECT indexrelid::regclass, indisvalid
FROM pg_index
WHERE indexrelid = 'idx_orders_customer_id'::regclass;
```

## 5. Validating Index Usage

```sql
-- Check if your query uses the new index
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM orders WHERE customer_id = 'abc-123';

-- Look for "Index Scan" or "Index Only Scan" in output
-- NOT "Seq Scan"
```

## References
- [PostgreSQL CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html)
- [pg_stat_user_tables](https://www.postgresql.org/docs/current/monitoring-stats.html#MONITORING-PG-STAT-ALL-TABLES-VIEW)
