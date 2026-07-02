# Detecting and Fixing N+1 Queries

**Impact: CRITICAL** -- Fixing N+1 queries reduces database round trips 10-100x

---

## 1. What Is N+1?

```
N+1 problem: 1 query to fetch a list, then N queries to fetch related data for each item.

Example: Fetching 100 orders and their customers:
  Query 1: SELECT * FROM orders LIMIT 100;           -- 1 query
  Query 2-101: SELECT * FROM customers WHERE id = ?;  -- 100 queries!
  Total: 101 queries instead of 1-2
```

## 2. Detecting N+1

```sql
-- Enable pg_stat_statements to find repeated query patterns
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Find queries executed many times with low individual cost
SELECT query, calls, mean_exec_time, total_exec_time
FROM pg_stat_statements
WHERE calls > 100
  AND mean_exec_time < 5   -- fast individually
ORDER BY calls DESC
LIMIT 20;

-- Look for: SELECT * FROM X WHERE id = $1 with thousands of calls
```

## 3. Fix: Use JOINs

Incorrect:
```python
# ❌ N+1: one query per order
orders = db.execute("SELECT * FROM orders LIMIT 100").fetchall()
for order in orders:
    customer = db.execute("SELECT * FROM customers WHERE id = %s", [order['customer_id']]).fetchone()
```

Correct:
```python
# ✅ Single query with JOIN
results = db.execute("""
    SELECT o.*, c.name AS customer_name, c.email AS customer_email
    FROM orders o
    JOIN customers c ON c.id = o.customer_id
    LIMIT 100
""").fetchall()
```

## 4. Fix: Batch Loading with IN Clause

```python
# ✅ Two queries instead of 101
orders = db.execute("SELECT * FROM orders LIMIT 100").fetchall()
customer_ids = list(set(o['customer_id'] for o in orders))

customers = db.execute(
    "SELECT * FROM customers WHERE id = ANY(%s)",
    [customer_ids]
).fetchall()

# Build lookup map
customer_map = {c['id']: c for c in customers}
for order in orders:
    order['customer'] = customer_map[order['customer_id']]
```

## 5. Fix: Lateral Joins for Top-N Per Group

```sql
-- Get latest 3 orders per customer (without N+1)
SELECT c.id, c.name, o.id AS order_id, o.total, o.created_at
FROM customers c
CROSS JOIN LATERAL (
    SELECT * FROM orders
    WHERE customer_id = c.id
    ORDER BY created_at DESC
    LIMIT 3
) o;
```

## References
- [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/current/sql-explain.html)
- [pg_stat_statements](https://www.postgresql.org/docs/current/pgstatstatements.html)
