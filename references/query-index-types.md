# Index Type Selection Guide

**Impact: CRITICAL** -- Choosing the right index type improves performance 10-100x for specific workloads

---

## 1. B-tree (Default)

Best for: equality and range queries on scalar values.

```sql
-- Default index type — used for =, <, >, <=, >=, BETWEEN, IN, IS NULL
CREATE INDEX idx_orders_created ON orders(created_at);

-- Supports ORDER BY efficiently
SELECT * FROM orders WHERE created_at > '2024-01-01' ORDER BY created_at;

-- Supports UNIQUE constraints
CREATE UNIQUE INDEX idx_users_email ON users(email);
```

When NOT to use: full-text search, array containment, geometric data.

## 2. GIN (Generalized Inverted Index)

Best for: JSONB, arrays, full-text search, and tsvector columns.

```sql
-- JSONB containment queries
CREATE INDEX idx_policies_patterns ON policies USING GIN (patterns);
SELECT * FROM policies WHERE patterns @> '{"type": "email"}';

-- Array containment
CREATE INDEX idx_tags ON articles USING GIN (tags);
SELECT * FROM articles WHERE tags @> ARRAY['postgresql'];

-- Full-text search
CREATE INDEX idx_search ON documents USING GIN (to_tsvector('english', content));
SELECT * FROM documents WHERE to_tsvector('english', content) @@ to_tsquery('postgresql & indexing');
```

Trade-off: Slower to update than B-tree. Use `gin_pending_list_limit` to tune.

## 3. GiST (Generalized Search Tree)

Best for: geometric data, range types, nearest-neighbor, full-text search (smaller/faster updates than GIN).

```sql
-- Range type queries (overlaps, contains)
CREATE INDEX idx_events_period ON events USING GiST (tsrange(start_time, end_time));
SELECT * FROM events WHERE tsrange(start_time, end_time) && tsrange('2024-01-01', '2024-02-01');

-- PostGIS spatial queries
CREATE INDEX idx_locations_geom ON locations USING GiST (geom);
SELECT * FROM locations WHERE ST_DWithin(geom, ST_MakePoint(-73.99, 40.73)::geography, 1000);

-- Full-text search (smaller index, faster updates, slightly slower reads than GIN)
CREATE INDEX idx_search_gist ON documents USING GiST (to_tsvector('english', content));
```

## 4. BRIN (Block Range Index)

Best for: large tables with naturally ordered data (time-series, append-only). Very small index size.

```sql
-- Time-series data where rows are inserted in order
CREATE INDEX idx_events_created ON events USING BRIN (created_at);

-- BRIN stores min/max per block range (default 128 pages)
-- Index size: ~1000x smaller than B-tree
-- Trade-off: less precise, scans more blocks

-- Check if data is well-correlated (correlation close to 1.0 or -1.0):
SELECT attname, correlation
FROM pg_stats
WHERE tablename = 'events' AND attname = 'created_at';
-- correlation > 0.9 → BRIN is effective
```

## 5. Hash Index

Best for: equality-only lookups (no range queries). Slightly faster than B-tree for = operations.

```sql
CREATE INDEX idx_sessions_token ON sessions USING HASH (token);

-- Only supports = operator
SELECT * FROM sessions WHERE token = 'abc123';

-- Note: Hash indexes have been crash-safe since PostgreSQL 10
-- Still limited: no range queries, no multicolumn, no UNIQUE
```

## 6. Quick Selection Guide

| Data Type / Query Pattern | Index Type |
|---------------------------|------------|
| Equality, range, ORDER BY | B-tree |
| JSONB `@>`, `?`, `?&` | GIN |
| Array `@>`, `&&` | GIN |
| Full-text `@@` (read-heavy) | GIN |
| Full-text `@@` (write-heavy) | GiST |
| Range overlap `&&` | GiST |
| PostGIS spatial | GiST |
| Time-series (ordered inserts) | BRIN |
| Equality-only, high volume | Hash |

## References
- [PostgreSQL Index Types](https://www.postgresql.org/docs/current/indexes-types.html)
- [GIN Indexes](https://www.postgresql.org/docs/current/gin.html)
- [GiST Indexes](https://www.postgresql.org/docs/current/gist.html)
- [BRIN Indexes](https://www.postgresql.org/docs/current/brin.html)
