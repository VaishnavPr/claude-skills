# Covering Indexes (INCLUDE Clause)

**Impact: HIGH** -- Index-only scans avoid heap fetches, improving performance 2-5x

---

## 1. What Is a Covering Index?

A covering index includes all columns needed by a query, allowing PostgreSQL to satisfy the query entirely from the index (index-only scan) without visiting the table heap.

```sql
-- Query pattern: look up order status and total by customer
SELECT status, total FROM orders WHERE customer_id = 'abc-123';
```

Incorrect:
```sql
-- Standard index: requires heap fetch for status and total columns
CREATE INDEX idx_orders_customer ON orders(customer_id);
-- Result: Index Scan (still needs to read table rows for status, total)
```

Correct:
```sql
-- Covering index: includes non-key columns
CREATE INDEX idx_orders_customer_covering
    ON orders(customer_id) INCLUDE (status, total);
-- Result: Index Only Scan (all data in the index itself)
```

## 2. INCLUDE vs Adding to Index Key

```sql
-- INCLUDE columns are NOT part of the sort order
-- They are stored in leaf pages only, not used for searching

-- This: (searchable on customer_id only, status/total just stored)
CREATE INDEX idx1 ON orders(customer_id) INCLUDE (status, total);

-- vs This: (searchable on all three columns, larger index)
CREATE INDEX idx2 ON orders(customer_id, status, total);

-- Use INCLUDE when you only filter/sort on customer_id
-- Use composite key when you also filter on status or total
```

## 3. When to Use Covering Indexes

```sql
-- Ideal for: frequent queries that SELECT a small set of columns

-- Example: dashboard summary query
CREATE INDEX idx_orders_dashboard
    ON orders(tenant_id, status)
    INCLUDE (total, created_at);

-- This query now uses Index Only Scan:
SELECT status, count(*), sum(total)
FROM orders
WHERE tenant_id = 'abc'
GROUP BY status;
```

## 4. Verify Index-Only Scan

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT status, total FROM orders WHERE customer_id = 'abc-123';

-- Look for: "Index Only Scan using idx_orders_customer_covering"
-- Check: "Heap Fetches: 0" (or very low number)

-- Note: High heap fetches mean the visibility map isn't up to date
-- Run VACUUM to update it:
VACUUM orders;
```

## References
- [PostgreSQL Index-Only Scans](https://www.postgresql.org/docs/current/indexes-index-only-scans.html)
- [CREATE INDEX INCLUDE](https://www.postgresql.org/docs/current/sql-createindex.html)
