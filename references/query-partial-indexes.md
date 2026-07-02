# Partial Indexes

**Impact: HIGH** -- Conditional indexes with WHERE are 5-20x smaller and faster than full indexes

---

## 1. What Is a Partial Index?

A partial index covers only rows that match a WHERE condition. This reduces index size, speeds up writes, and improves read performance for the filtered subset.

Incorrect:
```sql
-- Full index on status: includes all rows including 95% that are 'completed'
CREATE INDEX idx_orders_status ON orders(status);

-- Most queries only care about active orders
SELECT * FROM orders WHERE status = 'pending';
```

Correct:
```sql
-- Partial index: only indexes the 5% of rows that matter
CREATE INDEX idx_orders_pending ON orders(status)
    WHERE status = 'pending';

-- 20x smaller index, faster scans, faster inserts for completed orders
SELECT * FROM orders WHERE status = 'pending';
```

## 2. Common Use Cases

```sql
-- Active/enabled records only
CREATE INDEX idx_users_active ON users(email)
    WHERE active = true;

-- Unprocessed queue items
CREATE INDEX idx_jobs_pending ON jobs(created_at)
    WHERE processed_at IS NULL;

-- Soft-delete: only index non-deleted rows
CREATE INDEX idx_orders_not_deleted ON orders(customer_id, created_at)
    WHERE deleted_at IS NULL;

-- High-severity items
CREATE INDEX idx_alerts_critical ON alerts(created_at)
    WHERE severity IN ('HIGH', 'CRITICAL');
```

## 3. Partial Unique Indexes

```sql
-- Unique email only among active users (allow duplicate emails for deactivated)
CREATE UNIQUE INDEX idx_users_email_active ON users(email)
    WHERE active = true;

-- Only one "primary" address per customer
CREATE UNIQUE INDEX idx_addresses_primary ON addresses(customer_id)
    WHERE is_primary = true;
```

## 4. Matching Queries to Partial Indexes

```sql
-- PostgreSQL only uses a partial index when the query's WHERE clause
-- implies the index's WHERE condition

-- ✅ Uses partial index (exact match):
SELECT * FROM orders WHERE status = 'pending';

-- ✅ Uses partial index (implies the condition):
SELECT * FROM orders WHERE status = 'pending' AND customer_id = 'abc';

-- ❌ Does NOT use partial index (different condition):
SELECT * FROM orders WHERE status = 'shipped';

-- ❌ Does NOT use partial index (no status filter):
SELECT * FROM orders WHERE customer_id = 'abc';
```

## 5. Verify Partial Index Usage

```sql
-- Check index size savings
SELECT indexrelid::regclass AS index_name,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_index
WHERE indrelid = 'orders'::regclass;

-- Compare partial vs full index size to confirm savings
```

## References
- [PostgreSQL Partial Indexes](https://www.postgresql.org/docs/current/indexes-partial.html)
