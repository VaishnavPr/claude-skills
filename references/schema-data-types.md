# PostgreSQL Data Type Selection

**Impact: HIGH** -- Correct data types prevent bugs, save storage, and enable proper operations

---

## 1. Timestamps: Always Use timestamptz

Incorrect:
```sql
-- timestamp WITHOUT time zone: loses timezone information
CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP DEFAULT now()  -- Ambiguous timezone!
);
-- now() returns server timezone, queries from different timezones get wrong results
```

Correct:
```sql
-- timestamptz: stores in UTC, converts to client timezone on display
CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()  -- Always UTC internally
);
-- All timezone conversions handled automatically
```

## 2. Text Types: Use text or varchar

```sql
-- Prefer text for variable-length strings (no performance difference vs varchar)
CREATE TABLE users (
    name TEXT NOT NULL,            -- No length limit (use CHECK if needed)
    email TEXT NOT NULL,
    bio TEXT                       -- Nullable for optional fields
);

-- varchar(n) only if you have a real constraint
CREATE TABLE codes (
    country_code VARCHAR(2) NOT NULL,  -- ISO codes: real max length
    postal_code VARCHAR(20) NOT NULL
);

-- NEVER use char(n) — pads with spaces, wastes storage, causes comparison bugs
-- ❌ char(100) stores "hello" as "hello" + 95 spaces
```

## 3. Numeric Types

```sql
-- Money/financial: NUMERIC (exact precision)
CREATE TABLE transactions (
    amount NUMERIC(12, 2) NOT NULL,  -- Exact: no floating point errors
    -- NOT: DOUBLE PRECISION or FLOAT (inexact rounding)
    -- NOT: MONEY type (locale-dependent, hard to work with)
    currency VARCHAR(3) NOT NULL DEFAULT 'USD'
);

-- Counts and IDs: INTEGER or BIGINT
CREATE TABLE counters (
    views INTEGER NOT NULL DEFAULT 0,        -- Up to 2.1 billion
    total_bytes BIGINT NOT NULL DEFAULT 0    -- Up to 9.2 quintillion
);
-- Don't use SMALLINT to "save space" unless you have billions of rows
```

## 4. Boolean: Use boolean, Not Integer

```sql
-- Correct: native boolean
CREATE TABLE features (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    is_enabled BOOLEAN NOT NULL DEFAULT false,
    is_visible BOOLEAN NOT NULL DEFAULT true
);

-- Incorrect: using integer or text for boolean values
-- ❌ is_enabled INTEGER DEFAULT 0
-- ❌ status VARCHAR(5) DEFAULT 'false'
```

## 5. JSON: Use jsonb, Not json

```sql
-- jsonb: binary format, supports indexing, equality checks, containment
CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX idx_events_metadata ON events USING GIN (metadata);

-- json: text storage, no indexing, must reparse on every access
-- Only use json if you need to preserve exact formatting/key order
```

## 6. Enums vs Check Constraints

```sql
-- CHECK constraint (recommended): easier to modify
CREATE TABLE orders (
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'shipped', 'delivered', 'cancelled'))
);
-- Adding a value: ALTER TABLE orders DROP CONSTRAINT ...; ALTER TABLE ADD CONSTRAINT ...;

-- ENUM type: slightly more storage-efficient but hard to modify safely
CREATE TYPE order_status AS ENUM ('pending', 'processing', 'shipped', 'delivered');
-- Adding a value requires: ALTER TYPE order_status ADD VALUE 'cancelled';
-- Removing a value: not possible without recreating the type
```

## References
- [PostgreSQL Data Types](https://www.postgresql.org/docs/current/datatype.html)
- [Date/Time Types](https://www.postgresql.org/docs/current/datatype-datetime.html)
- [JSON Types](https://www.postgresql.org/docs/current/datatype-json.html)
