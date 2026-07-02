# Composite Index Column Ordering

**Impact: CRITICAL** -- Proper multi-column index ordering improves query performance 5-10x

---

## 1. Column Order Matters

The leftmost column in a composite index must appear in the WHERE clause for the index to be used. Order columns by: equality filters first, then range filters, then sort columns.

Incorrect:
```sql
-- Index on (created_at, status) — wrong order
CREATE INDEX idx_orders_created_status ON orders(created_at, status);

-- This query can't efficiently use the index (range on created_at first)
SELECT * FROM orders WHERE status = 'pending' AND created_at > '2024-01-01';
```

Correct:
```sql
-- Index on (status, created_at) — equality first, then range
CREATE INDEX idx_orders_status_created ON orders(status, created_at);

-- Efficiently uses index: equality on status, then range on created_at
SELECT * FROM orders WHERE status = 'pending' AND created_at > '2024-01-01';
```

## 2. The Equality-Range-Sort Rule

```sql
-- Perfect composite index for this query pattern:
-- WHERE tenant_id = ? AND status = ? AND created_at > ? ORDER BY created_at
CREATE INDEX idx_orders_tenant_status_created
    ON orders(tenant_id, status, created_at);

-- 1. tenant_id  = equality filter  (leftmost)
-- 2. status     = equality filter
-- 3. created_at = range filter + sort column (rightmost)
```

## 3. When Composite Indexes Are Not Used

```sql
-- This composite index:
CREATE INDEX idx_orders_a_b_c ON orders(a, b, c);

-- ✅ Used: WHERE a = 1
-- ✅ Used: WHERE a = 1 AND b = 2
-- ✅ Used: WHERE a = 1 AND b = 2 AND c = 3
-- ❌ NOT used: WHERE b = 2 (missing leftmost column)
-- ❌ NOT used: WHERE c = 3 (missing leftmost columns)
-- ⚠️ Partial: WHERE a = 1 AND c = 3 (skips b, only uses a)
```

## 4. Verify Column Order Effectiveness

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM orders
WHERE tenant_id = 'abc' AND status = 'pending'
  AND created_at > '2024-01-01'
ORDER BY created_at;

-- Good: "Index Scan" with low rows examined
-- Bad: "Index Scan" followed by "Sort" (sort column not in index)
```

## References
- [PostgreSQL Multicolumn Indexes](https://www.postgresql.org/docs/current/indexes-multicolumn.html)
- [Index Column Ordering](https://www.postgresql.org/docs/current/indexes-ordering.html)
