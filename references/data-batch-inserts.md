# Batch Insert Patterns

**Impact: HIGH** -- Batch inserts are 10-100x faster than individual INSERT statements

---

## 1. Multi-Row INSERT

Incorrect:
```python
# ❌ One INSERT per row: 1000 round trips
for item in items:
    db.execute("INSERT INTO events (type, data) VALUES (%s, %s)", [item['type'], item['data']])
```

Correct:
```python
# ✅ Single multi-row INSERT
from psycopg.sql import SQL, Placeholder

values = [(item['type'], item['data']) for item in items]

with db.cursor() as cur:
    cur.executemany(
        "INSERT INTO events (type, data) VALUES (%s, %s)",
        values
    )
```

## 2. unnest() for Bulk Inserts

```sql
-- Fastest pure-SQL batch insert pattern
INSERT INTO events (type, payload, created_at)
SELECT unnest, payload, now()
FROM unnest(
    ARRAY['click', 'view', 'purchase']::text[],
    ARRAY['{"page":"home"}', '{"page":"product"}', '{"item":"widget"}']::jsonb[]
) AS t(unnest, payload);
```

```python
# Python with unnest
types = ['click', 'view', 'purchase']
payloads = ['{"page":"home"}', '{"page":"product"}', '{"item":"widget"}']

db.execute("""
    INSERT INTO events (type, payload)
    SELECT * FROM unnest(%s::text[], %s::jsonb[])
""", [types, payloads])
```

## 3. COPY for Maximum Throughput

```sql
-- COPY is the fastest way to load data (bypasses SQL parser)
COPY events (type, payload, created_at) FROM STDIN WITH (FORMAT csv);
```

```python
# Python: use copy_from for large datasets
import io

buffer = io.StringIO()
for item in items:
    buffer.write(f"{item['type']}\t{item['data']}\t{item['created_at']}\n")
buffer.seek(0)

with db.cursor() as cur:
    with cur.copy("COPY events (type, payload, created_at) FROM STDIN") as copy:
        copy.write(buffer.read())
```

## 4. Performance Comparison

```
Method                  | 10K rows  | 100K rows
------------------------|-----------|----------
Individual INSERT       | 10s       | 100s
Multi-row INSERT        | 0.5s      | 5s
unnest()                | 0.3s      | 3s
COPY                    | 0.1s      | 1s
```

## 5. Batch Size Tuning

```python
# Don't insert all rows in one giant statement — batch in chunks
BATCH_SIZE = 1000

for i in range(0, len(items), BATCH_SIZE):
    batch = items[i:i + BATCH_SIZE]
    db.executemany(
        "INSERT INTO events (type, data) VALUES (%s, %s)",
        [(item['type'], item['data']) for item in batch]
    )
    db.commit()  # Commit each batch to avoid holding long transactions
```

## References
- [PostgreSQL COPY](https://www.postgresql.org/docs/current/sql-copy.html)
- [PostgreSQL INSERT](https://www.postgresql.org/docs/current/sql-insert.html)
