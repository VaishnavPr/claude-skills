# Foreign Key Column Indexes

**Impact: CRITICAL** -- Indexes on foreign key columns improve JOIN and CASCADE performance 10-100x

---

## 1. The Problem: Unindexed Foreign Keys

PostgreSQL does NOT automatically create indexes on foreign key columns. This leads to full table scans during JOINs and CASCADE operations.

Incorrect:
```sql
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id),
    -- No index on customer_id → slow JOINs and CASCADE deletes
    product_id UUID NOT NULL REFERENCES products(id)
    -- No index on product_id either
);
```

Correct:
```sql
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id),
    product_id UUID NOT NULL REFERENCES products(id)
);

-- Always create indexes on FK columns
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
CREATE INDEX idx_orders_product_id ON orders(product_id);
```

## 2. Why FK Indexes Matter

```sql
-- Without index on orders.customer_id:
-- This JOIN does a sequential scan on orders (O(n)):
SELECT c.name, o.total
FROM customers c JOIN orders o ON o.customer_id = c.id
WHERE c.id = 'abc-123';

-- CASCADE DELETE scans entire orders table:
DELETE FROM customers WHERE id = 'abc-123';
-- → Seq Scan on orders to find matching customer_id (every row checked)

-- With index: both operations use Index Scan (O(log n))
```

## 3. Detecting Missing FK Indexes

```sql
-- Find foreign keys without corresponding indexes
SELECT
    tc.table_name,
    kcu.column_name,
    tc.constraint_name
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
    ON tc.constraint_name = kcu.constraint_name
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND NOT EXISTS (
    SELECT 1 FROM pg_indexes pi
    WHERE pi.tablename = tc.table_name
      AND pi.indexdef LIKE '%' || kcu.column_name || '%'
  );
```

## 4. Multi-Column FK Indexes

```sql
-- Composite foreign key
ALTER TABLE order_items
    ADD CONSTRAINT fk_order_items_order
    FOREIGN KEY (tenant_id, order_id) REFERENCES orders(tenant_id, id);

-- Index must match the FK column order
CREATE INDEX idx_order_items_tenant_order
    ON order_items(tenant_id, order_id);
```

## References
- [PostgreSQL Foreign Keys](https://www.postgresql.org/docs/current/ddl-constraints.html#DDL-CONSTRAINTS-FK)
- [PostgreSQL Indexes](https://www.postgresql.org/docs/current/indexes.html)
