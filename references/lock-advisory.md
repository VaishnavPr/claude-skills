# Advisory Locks

**Impact: MEDIUM** -- Application-level locking for coordination without table row locks

---

## 1. What Are Advisory Locks?

Advisory locks are application-managed locks that PostgreSQL tracks but doesn't enforce. Useful for coordinating across processes without locking table rows.

```sql
-- Session-level advisory lock (held until session ends or explicit unlock)
SELECT pg_advisory_lock(12345);       -- Blocks if lock is held
SELECT pg_advisory_unlock(12345);     -- Release the lock

-- Transaction-level advisory lock (released at COMMIT/ROLLBACK)
SELECT pg_advisory_xact_lock(12345);  -- No manual unlock needed

-- Try-lock (non-blocking, returns true/false)
SELECT pg_try_advisory_lock(12345);   -- Returns false if already locked
```

## 2. Use Case: Prevent Duplicate Processing

```python
def process_tenant_import(conn, tenant_id):
    # Use tenant_id hash as lock key to prevent parallel imports for same tenant
    lock_id = hash(str(tenant_id)) % (2**31)

    with conn.transaction():
        acquired = conn.execute(
            "SELECT pg_try_advisory_xact_lock(%s)", [lock_id]
        ).fetchone()[0]

        if not acquired:
            raise Exception("Import already in progress for this tenant")

        # Safe to proceed — no other worker is importing for this tenant
        do_import(conn, tenant_id)
    # Lock automatically released at transaction end
```

## 3. Use Case: Singleton Cron Jobs

```sql
-- Only one instance of a cron job runs at a time
-- Lock key: unique identifier for the job type

-- Try to acquire lock (non-blocking)
SELECT pg_try_advisory_lock(hashtext('daily_cleanup'));
-- Returns true: run the job
-- Returns false: another instance is running, skip

-- Release when done
SELECT pg_advisory_unlock(hashtext('daily_cleanup'));
```

## 4. Two-Key Advisory Locks

```sql
-- Use two integer keys for namespacing
-- (class_id, object_id) pattern
SELECT pg_advisory_lock(1, 42);      -- Class 1, Object 42
SELECT pg_advisory_lock(2, 42);      -- Class 2, Object 42 (different lock)

-- Example: lock by (table_oid, row_id)
SELECT pg_advisory_lock(
    'orders'::regclass::integer,
    hashtext('order-uuid-here')
);
```

## 5. Monitoring Advisory Locks

```sql
-- View current advisory locks
SELECT pid, locktype, classid, objid, mode, granted
FROM pg_locks
WHERE locktype = 'advisory';

-- Find sessions holding advisory locks
SELECT a.pid, a.usename, a.query, l.classid, l.objid
FROM pg_locks l
JOIN pg_stat_activity a ON a.pid = l.pid
WHERE l.locktype = 'advisory';
```

## References
- [PostgreSQL Advisory Locks](https://www.postgresql.org/docs/current/explicit-locking.html#ADVISORY-LOCKS)
- [Advisory Lock Functions](https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-ADVISORY-LOCKS)
