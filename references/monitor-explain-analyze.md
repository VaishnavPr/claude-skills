# Reading EXPLAIN ANALYZE Output

**Impact: HIGH** -- Understanding query plans is essential for diagnosing slow queries

---

## 1. Basic Usage

```sql
-- EXPLAIN: shows estimated plan (does not execute)
EXPLAIN SELECT * FROM orders WHERE customer_id = 'abc-123';

-- EXPLAIN ANALYZE: shows actual execution (runs the query!)
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT * FROM orders WHERE customer_id = 'abc-123';

-- ⚠️ ANALYZE executes the query — wrap mutations in a transaction and rollback:
BEGIN;
EXPLAIN (ANALYZE, BUFFERS)
DELETE FROM orders WHERE status = 'cancelled';
ROLLBACK;
```

## 2. Key Metrics to Check

```
Seq Scan on orders  (cost=0.00..1523.00 rows=1 width=120)
                     (actual time=45.123..45.130 rows=1 loops=1)
  Filter: (customer_id = 'abc-123')
  Rows Removed by Filter: 99999
  Buffers: shared hit=523

Key metrics:
- actual time: first row..last row in milliseconds
- rows: actual rows returned (compare to estimate)
- Rows Removed by Filter: rows scanned but not returned (high = missing index)
- Buffers: shared hit (cache) vs shared read (disk)
- loops: number of times this node executed
```

## 3. Good vs Bad Plan Nodes

```
GOOD (fast):
  ✅ Index Scan / Index Only Scan — uses index
  ✅ Bitmap Index Scan + Bitmap Heap Scan — efficient for many rows
  ✅ Nested Loop (with index on inner) — fast for small result sets

BAD (investigate):
  ❌ Seq Scan on large table — missing index
  ❌ Nested Loop (with Seq Scan on inner) — missing join index
  ❌ Sort (external merge) — insufficient work_mem
  ❌ Hash Join (batched to disk) — insufficient work_mem
  ❌ Rows Removed by Filter: very high — inefficient filtering
```

## 4. Common Pitfalls

```sql
-- Pitfall 1: Estimated vs actual rows differ wildly
-- Fix: Run ANALYZE to update table statistics
ANALYZE orders;

-- Pitfall 2: Index exists but not used
-- Possible causes:
--   - Table is small (seq scan is faster)
--   - Query uses function on indexed column: WHERE lower(email) = 'x'
--     Fix: CREATE INDEX ON users(lower(email));
--   - Type mismatch: WHERE id = '123' (id is integer, '123' is text)

-- Pitfall 3: Sort node after index scan
-- Index doesn't match ORDER BY direction
-- Fix: CREATE INDEX ON orders(created_at DESC);
```

## 5. EXPLAIN Format Options

```sql
-- Text format (default, human-readable)
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) SELECT ...;

-- JSON format (for tools like pgMustard, explain.dalibo.com)
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT ...;

-- Useful additions:
-- VERBOSE: shows output columns
-- SETTINGS: shows non-default settings affecting the plan
-- WAL: shows WAL usage (for writes)
EXPLAIN (ANALYZE, BUFFERS, VERBOSE, SETTINGS) SELECT ...;
```

## References
- [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/current/sql-explain.html)
- [Using EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html)
- [explain.dalibo.com](https://explain.dalibo.com/) — visual plan analysis
