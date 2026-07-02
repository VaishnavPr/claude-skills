# Primary Key Selection

**Impact: HIGH** -- Correct primary key choice affects storage, indexing, and distributed system compatibility

---

## 1. UUID vs Serial/Identity

```sql
-- UUID: globally unique, safe for distributed systems
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    -- gen_random_uuid() is built-in since PostgreSQL 13
    customer_id UUID NOT NULL,
    total NUMERIC(10,2)
);

-- IDENTITY (modern serial): auto-incrementing, smaller, faster joins
CREATE TABLE orders (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id UUID NOT NULL,
    total NUMERIC(10,2)
);
```

| Aspect | UUID | BIGINT IDENTITY |
|--------|------|-----------------|
| Size | 16 bytes | 8 bytes |
| Index size | ~2x larger | Baseline |
| Distributed-safe | Yes | No (gaps, conflicts) |
| Enumerable | No (secure) | Yes (guessable) |
| Insert performance | Slightly slower | Faster |

## 2. UUIDv7 for Sortable UUIDs

```sql
-- UUIDv7 includes a timestamp prefix → naturally sorted by creation time
-- Available via pgcrypto extension or application-generated
-- Better B-tree locality than random UUIDv4

-- If your application generates UUIDv7:
CREATE TABLE events (
    id UUID PRIMARY KEY,  -- Application provides UUIDv7
    event_type TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- Benefits: UUID uniqueness + B-tree friendly ordering + implicit time sorting
```

## 3. Natural vs Surrogate Keys

```sql
-- Natural key: uses real-world attribute (email, SSN, ISBN)
CREATE TABLE users (
    email TEXT PRIMARY KEY,
    name TEXT NOT NULL
);
-- Pros: no extra column, meaningful joins
-- Cons: may change (email), can be large (slow joins), privacy concerns

-- Surrogate key: system-generated (recommended)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL
);
-- Pros: stable, small, never changes
-- Cons: extra column, meaningless on its own
```

## 4. Composite Primary Keys

```sql
-- For junction/join tables
CREATE TABLE team_members (
    team_id UUID NOT NULL REFERENCES teams(id),
    user_id UUID NOT NULL REFERENCES users(id),
    role TEXT NOT NULL DEFAULT 'member',
    PRIMARY KEY (team_id, user_id)
);

-- For time-series with natural partitioning
CREATE TABLE metrics (
    sensor_id UUID NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (sensor_id, recorded_at)
);
```

## References
- [PostgreSQL Data Types](https://www.postgresql.org/docs/current/datatype.html)
- [UUID Type](https://www.postgresql.org/docs/current/datatype-uuid.html)
- [CREATE TABLE](https://www.postgresql.org/docs/current/sql-createtable.html)
