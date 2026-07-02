# Constraint Design and Safe Migrations

**Impact: HIGH** -- Constraints enforce data integrity at the database level regardless of application code

---

## 1. NOT NULL Constraints

```sql
-- Adding NOT NULL to an existing column safely:

-- Step 1: Add a CHECK constraint as NOT VALID (no lock, no scan)
ALTER TABLE orders ADD CONSTRAINT orders_status_not_null
    CHECK (status IS NOT NULL) NOT VALID;

-- Step 2: Validate in the background (ShareUpdateExclusiveLock, not AccessExclusiveLock)
ALTER TABLE orders VALIDATE CONSTRAINT orders_status_not_null;

-- Step 3: Now safe to set NOT NULL (PostgreSQL knows the CHECK is valid)
ALTER TABLE orders ALTER COLUMN status SET NOT NULL;

-- Step 4: Drop the redundant CHECK constraint
ALTER TABLE orders DROP CONSTRAINT orders_status_not_null;
```

## 2. CHECK Constraints

```sql
-- Inline CHECK
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    status TEXT NOT NULL CHECK (status IN ('active', 'draft', 'archived'))
);

-- Named CHECK (easier to modify later)
ALTER TABLE products ADD CONSTRAINT products_price_positive
    CHECK (price >= 0);

-- Multi-column CHECK
ALTER TABLE events ADD CONSTRAINT events_time_order
    CHECK (end_time > start_time);
```

## 3. UNIQUE Constraints

```sql
-- Single column
ALTER TABLE users ADD CONSTRAINT users_email_unique UNIQUE (email);

-- Multi-column (composite uniqueness)
ALTER TABLE subscriptions ADD CONSTRAINT subscriptions_user_plan_unique
    UNIQUE (user_id, plan_id);

-- Adding UNIQUE concurrently (for large tables)
CREATE UNIQUE INDEX CONCURRENTLY idx_users_email_unique ON users(email);
-- Then optionally:
ALTER TABLE users ADD CONSTRAINT users_email_unique UNIQUE USING INDEX idx_users_email_unique;
```

## 4. EXCLUSION Constraints

```sql
-- Prevent overlapping time ranges (requires btree_gist extension)
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE reservations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_id UUID NOT NULL,
    during TSTZRANGE NOT NULL,
    EXCLUDE USING GiST (room_id WITH =, during WITH &&)
);
-- Prevents double-booking: no two reservations for the same room can overlap
```

## 5. Safe Constraint Migration Patterns

```sql
-- Adding a foreign key without locking:

-- Step 1: Add FK as NOT VALID (instant, no scan)
ALTER TABLE orders ADD CONSTRAINT fk_orders_customer
    FOREIGN KEY (customer_id) REFERENCES customers(id) NOT VALID;

-- Step 2: Validate in background (scans but doesn't block writes)
ALTER TABLE orders VALIDATE CONSTRAINT fk_orders_customer;

-- Dropping a constraint (instant):
ALTER TABLE orders DROP CONSTRAINT fk_orders_customer;
```

## References
- [PostgreSQL Constraints](https://www.postgresql.org/docs/current/ddl-constraints.html)
- [ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html)
