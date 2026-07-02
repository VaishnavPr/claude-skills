# Keyset (Cursor) Pagination

**Impact: HIGH** -- Keyset pagination is O(1) vs O(n) for OFFSET-based pagination

---

## 1. The Problem with OFFSET

Incorrect:
```sql
-- Page 1: fast
SELECT * FROM orders ORDER BY created_at DESC LIMIT 20 OFFSET 0;

-- Page 500: PostgreSQL must scan and discard 10,000 rows!
SELECT * FROM orders ORDER BY created_at DESC LIMIT 20 OFFSET 9980;
-- Gets slower linearly as OFFSET increases
```

## 2. Keyset Pagination (Cursor-Based)

Correct:
```sql
-- Page 1: no cursor yet
SELECT id, status, total, created_at
FROM orders
ORDER BY created_at DESC, id DESC
LIMIT 20;

-- Page 2+: use last row's values as cursor
SELECT id, status, total, created_at
FROM orders
WHERE (created_at, id) < ('2024-01-15T10:30:00Z', 'last-uuid-here')
ORDER BY created_at DESC, id DESC
LIMIT 20;

-- Always O(1) performance regardless of page depth
-- Requires index on (created_at DESC, id DESC)
```

## 3. Index for Keyset Pagination

```sql
-- Index must match the ORDER BY clause exactly
CREATE INDEX idx_orders_cursor ON orders(created_at DESC, id DESC);

-- For filtered queries, include the filter column first
CREATE INDEX idx_orders_tenant_cursor
    ON orders(tenant_id, created_at DESC, id DESC);

-- Filtered keyset query
SELECT id, status, total, created_at
FROM orders
WHERE tenant_id = 'abc'
  AND (created_at, id) < ('2024-01-15T10:30:00Z', 'last-uuid')
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

## 4. API Design Pattern

```python
# Encode cursor as opaque token
import base64, json

def encode_cursor(created_at, id):
    return base64.b64encode(json.dumps({"c": str(created_at), "i": str(id)}).encode()).decode()

def decode_cursor(cursor):
    data = json.loads(base64.b64decode(cursor))
    return data["c"], data["i"]

# API: GET /orders?cursor=eyJj...&limit=20
def get_orders(cursor=None, limit=20):
    if cursor:
        created_at, last_id = decode_cursor(cursor)
        rows = db.execute("""
            SELECT * FROM orders
            WHERE (created_at, id) < (%s, %s)
            ORDER BY created_at DESC, id DESC
            LIMIT %s
        """, [created_at, last_id, limit + 1]).fetchall()
    else:
        rows = db.execute("""
            SELECT * FROM orders
            ORDER BY created_at DESC, id DESC
            LIMIT %s
        """, [limit + 1]).fetchall()

    has_more = len(rows) > limit
    rows = rows[:limit]
    next_cursor = encode_cursor(rows[-1]['created_at'], rows[-1]['id']) if has_more else None

    return {"data": rows, "next_cursor": next_cursor}
```

## 5. When OFFSET Is Acceptable

```sql
-- OFFSET is fine for:
-- Small datasets (< 10,000 rows)
-- Admin/internal tools where performance isn't critical
-- Queries with LIMIT that cap total results (e.g., search with max 100 results)

-- Use keyset pagination when:
-- Dataset > 10,000 rows
-- Users regularly paginate past page 10
-- API consumers need consistent performance
```

## References
- [PostgreSQL LIMIT and OFFSET](https://www.postgresql.org/docs/current/queries-limit.html)
- [Use the Index, Luke: Pagination](https://use-the-index-luke.com/no-offset)
