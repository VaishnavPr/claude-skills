# SKIP LOCKED for Queue Processing

**Impact: MEDIUM** -- SKIP LOCKED enables 10x throughput for job queue patterns without deadlocks

---

## 1. The Problem: Queue Table Contention

Incorrect:
```sql
-- Multiple workers competing for the same row
-- Worker 1:
BEGIN;
SELECT * FROM jobs WHERE status = 'pending' ORDER BY created_at LIMIT 1 FOR UPDATE;
-- Worker 2 blocks here waiting for the same row...
```

## 2. Solution: SKIP LOCKED

```sql
-- Worker 1:
BEGIN;
SELECT id, payload FROM jobs
WHERE status = 'pending'
ORDER BY created_at
LIMIT 1
FOR UPDATE SKIP LOCKED;
-- Locks one row, returns immediately

-- Worker 2 (concurrent):
SELECT id, payload FROM jobs
WHERE status = 'pending'
ORDER BY created_at
LIMIT 1
FOR UPDATE SKIP LOCKED;
-- Skips locked row, gets NEXT pending job immediately
```

## 3. Complete Job Queue Pattern

```sql
-- Claim a batch of jobs
WITH claimed AS (
    SELECT id FROM jobs
    WHERE status = 'pending'
    ORDER BY priority DESC, created_at
    LIMIT 10
    FOR UPDATE SKIP LOCKED
)
UPDATE jobs SET
    status = 'processing',
    started_at = now(),
    worker_id = current_setting('app.worker_id')
FROM claimed
WHERE jobs.id = claimed.id
RETURNING jobs.*;

-- After processing: mark complete or failed
UPDATE jobs SET status = 'completed', finished_at = now()
WHERE id = $1;

-- Or on failure:
UPDATE jobs SET status = 'failed', error = $2, retry_count = retry_count + 1
WHERE id = $1;
```

## 4. Job Queue Table Design

```sql
CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    queue_name TEXT NOT NULL DEFAULT 'default',
    payload JSONB NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    priority INTEGER NOT NULL DEFAULT 0,
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 3,
    worker_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    error TEXT
);

-- Partial index: only index pending jobs (the ones we query for)
CREATE INDEX idx_jobs_pending ON jobs(priority DESC, created_at)
    WHERE status = 'pending';
```

## References
- [PostgreSQL SELECT FOR UPDATE](https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE)
- [SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE)
