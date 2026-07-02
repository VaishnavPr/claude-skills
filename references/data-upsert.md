# Upsert Patterns (ON CONFLICT)

**Impact: MEDIUM** -- INSERT ... ON CONFLICT handles concurrent inserts safely without application-level locking

---

## 1. ON CONFLICT DO UPDATE (Upsert)

```sql
-- Insert or update: if email exists, update the name
INSERT INTO users (email, name, updated_at)
VALUES ('user@example.com', 'New Name', now())
ON CONFLICT (email)
DO UPDATE SET
    name = EXCLUDED.name,
    updated_at = EXCLUDED.updated_at;

-- EXCLUDED refers to the row that was proposed for insertion
```

## 2. ON CONFLICT DO NOTHING (Skip Duplicates)

```sql
-- Insert and silently skip duplicates
INSERT INTO tags (name)
VALUES ('postgresql'), ('indexing'), ('postgresql')  -- duplicate!
ON CONFLICT (name) DO NOTHING;
-- Only inserts 'postgresql' and 'indexing', skips the duplicate

-- Useful for idempotent event processing
INSERT INTO processed_events (event_id, processed_at)
VALUES ($1, now())
ON CONFLICT (event_id) DO NOTHING;
```

## 3. Conditional Upsert

```sql
-- Only update if the new data is "newer"
INSERT INTO products (sku, price, updated_at)
VALUES ('WIDGET-1', 29.99, '2024-06-15')
ON CONFLICT (sku)
DO UPDATE SET
    price = EXCLUDED.price,
    updated_at = EXCLUDED.updated_at
WHERE products.updated_at < EXCLUDED.updated_at;
-- Prevents overwriting newer data with older data
```

## 4. Batch Upsert with unnest

```sql
-- Upsert many rows at once
INSERT INTO inventory (product_id, warehouse_id, quantity)
SELECT * FROM unnest(
    ARRAY['prod-1', 'prod-2', 'prod-3']::text[],
    ARRAY['wh-1', 'wh-1', 'wh-2']::text[],
    ARRAY[100, 200, 50]::integer[]
)
ON CONFLICT (product_id, warehouse_id)
DO UPDATE SET quantity = EXCLUDED.quantity;
```

## 5. Knowing If Row Was Inserted or Updated

```sql
-- Use xmax system column: 0 = inserted, >0 = updated
INSERT INTO users (email, name)
VALUES ('user@example.com', 'Name')
ON CONFLICT (email)
DO UPDATE SET name = EXCLUDED.name
RETURNING *, (xmax = 0) AS inserted;
-- inserted = true → new row, false → updated existing row
```

## References
- [PostgreSQL INSERT ON CONFLICT](https://www.postgresql.org/docs/current/sql-insert.html#SQL-ON-CONFLICT)
