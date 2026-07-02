# Short Transactions

**Impact: HIGH** -- Long transactions cause lock contention, VACUUM bloat, and replication lag

---

## 1. Why Long Transactions Are Harmful

```
Long-running transactions cause:
1. Lock contention — held locks block other transactions
2. VACUUM bloat — dead tuples can't be cleaned while old transactions exist
3. Replication lag — logical replication slots hold WAL segments
4. Connection waste — connection held idle instead of serving other queries
```

## 2. Anti-Pattern: External Calls Inside Transactions

Incorrect:
```python
# ❌ Network call inside transaction holds locks for seconds
with conn.transaction():
    order = conn.execute("SELECT * FROM orders WHERE id = %s FOR UPDATE", [order_id]).fetchone()
    payment_result = payment_api.charge(order['total'])  # 2-5 second API call!
    conn.execute("UPDATE orders SET status = 'paid' WHERE id = %s", [order_id])
```

Correct:
```python
# ✅ External call outside transaction
order = conn.execute("SELECT * FROM orders WHERE id = %s", [order_id]).fetchone()
payment_result = payment_api.charge(order['total'])  # No lock held

with conn.transaction():
    conn.execute(
        "UPDATE orders SET status = 'paid' WHERE id = %s AND status = 'pending'",
        [order_id]
    )
    # Transaction is open for milliseconds, not seconds
```

## 3. Finding Long Transactions

```sql
-- Transactions open longer than 1 minute
SELECT pid, usename, state,
       now() - xact_start AS transaction_duration,
       now() - query_start AS query_duration,
       query
FROM pg_stat_activity
WHERE xact_start IS NOT NULL
  AND now() - xact_start > interval '1 minute'
ORDER BY transaction_duration DESC;

-- Check for VACUUM-blocking transactions
SELECT pid, xact_start, query
FROM pg_stat_activity
WHERE backend_xid IS NOT NULL OR backend_xmin IS NOT NULL
ORDER BY xact_start;
```

## 4. Preventing Long Transactions

```sql
-- Set idle-in-transaction timeout (auto-kill abandoned transactions)
ALTER ROLE api_service SET idle_in_transaction_session_timeout = '30s';

-- Set statement timeout (auto-kill runaway queries)
ALTER ROLE api_service SET statement_timeout = '15s';
```

## References
- [PostgreSQL Lock Management](https://www.postgresql.org/docs/current/runtime-config-locks.html)
- [VACUUM and Transaction IDs](https://www.postgresql.org/docs/current/routine-vacuuming.html)
