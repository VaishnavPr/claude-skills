# Deadlock Prevention

**Impact: HIGH** -- Consistent lock ordering and short transactions prevent deadlocks

---

## 1. How Deadlocks Happen

```sql
-- Transaction A:
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;  -- Locks row 1
UPDATE accounts SET balance = balance + 100 WHERE id = 2;  -- Waits for row 2

-- Transaction B (concurrent):
BEGIN;
UPDATE accounts SET balance = balance - 50 WHERE id = 2;   -- Locks row 2
UPDATE accounts SET balance = balance + 50 WHERE id = 1;   -- Waits for row 1 → DEADLOCK
```

## 2. Fix: Consistent Lock Ordering

```sql
-- Always lock rows in the same order (e.g., by ID ascending)

-- Transaction A:
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;  -- Lock 1 first
UPDATE accounts SET balance = balance + 100 WHERE id = 2;  -- Then lock 2
COMMIT;

-- Transaction B:
BEGIN;
UPDATE accounts SET balance = balance + 50 WHERE id = 1;   -- Lock 1 first (waits for A)
UPDATE accounts SET balance = balance - 50 WHERE id = 2;   -- Then lock 2
COMMIT;
-- No deadlock: B waits for A to finish, then proceeds
```

## 3. Application Pattern: Sort Before Locking

```python
def transfer(conn, from_id, to_id, amount):
    # Always lock in consistent order (lower ID first)
    first, second = sorted([from_id, to_id])

    with conn.transaction():
        conn.execute(
            "SELECT id FROM accounts WHERE id IN (%s, %s) ORDER BY id FOR UPDATE",
            [first, second]
        )
        conn.execute("UPDATE accounts SET balance = balance - %s WHERE id = %s", [amount, from_id])
        conn.execute("UPDATE accounts SET balance = balance + %s WHERE id = %s", [amount, to_id])
```

## 4. Deadlock Detection Settings

```sql
-- PostgreSQL detects deadlocks automatically (default: checks every 1s)
SHOW deadlock_timeout;  -- Default: 1s

-- Reduce for faster detection (at cost of more frequent checks)
ALTER SYSTEM SET deadlock_timeout = '200ms';
SELECT pg_reload_conf();

-- View recent deadlocks in logs
-- log_lock_waits = on  → logs when a query waits > deadlock_timeout
```

## 5. Monitoring Deadlocks

```sql
-- Check for current lock waits
SELECT blocked.pid AS blocked_pid,
       blocked.query AS blocked_query,
       blocking.pid AS blocking_pid,
       blocking.query AS blocking_query
FROM pg_stat_activity blocked
JOIN pg_locks bl ON bl.pid = blocked.pid
JOIN pg_locks bk ON bk.locktype = bl.locktype
    AND bk.database IS NOT DISTINCT FROM bl.database
    AND bk.relation IS NOT DISTINCT FROM bl.relation
    AND bk.page IS NOT DISTINCT FROM bl.page
    AND bk.tuple IS NOT DISTINCT FROM bl.tuple
    AND bk.pid != bl.pid
JOIN pg_stat_activity blocking ON blocking.pid = bk.pid
WHERE NOT bl.granted;
```

## References
- [PostgreSQL Deadlocks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-DEADLOCKS)
- [Lock Monitoring](https://www.postgresql.org/docs/current/monitoring-stats.html)
