# pgvector Performance Tuning

**Impact: HIGH** -- Proper resource configuration and pre-warming maximize vector search throughput

---

## 1. Memory Configuration

```sql
-- shared_buffers: cache for index and table pages
-- Recommendation: 25% of total RAM
ALTER SYSTEM SET shared_buffers = '4GB';  -- For 16GB RAM server

-- effective_cache_size: hint to planner about OS cache
-- Recommendation: 50-75% of total RAM
ALTER SYSTEM SET effective_cache_size = '12GB';

-- maintenance_work_mem: memory for index builds
-- Increase for faster HNSW/IVFFlat index creation
ALTER SYSTEM SET maintenance_work_mem = '2GB';

-- work_mem: per-operation sort memory
-- Increase if vector queries show "Sort Method: external merge"
SET work_mem = '256MB';
```

## 2. Pre-Warming Indexes

```sql
-- Load the index into shared buffers before queries hit
-- Prevents cold-start latency

CREATE EXTENSION IF NOT EXISTS pg_prewarm;

-- Prewarm the HNSW index
SELECT pg_prewarm('idx_documents_embedding');

-- Schedule via pg_cron or startup script:
-- SELECT pg_prewarm('idx_documents_embedding');
```

## 3. Parallel Query Execution

```sql
-- Enable parallel workers for vector scans
ALTER SYSTEM SET max_parallel_workers_per_gather = 4;
ALTER SYSTEM SET max_parallel_workers = 8;

-- Set parallel-safe table options
ALTER TABLE documents SET (parallel_workers = 4);

-- Verify parallel execution in EXPLAIN
EXPLAIN (ANALYZE)
SELECT * FROM documents ORDER BY embedding <=> query_vec LIMIT 10;
-- Look for: "Workers Planned: 4" / "Workers Launched: 4"
```

## 4. Monitoring Query Performance

```sql
-- Check index usage
SELECT indexrelid::regclass AS index_name,
       idx_scan, idx_tup_read, idx_tup_fetch,
       pg_size_pretty(pg_relation_size(indexrelid)) AS index_size
FROM pg_stat_user_indexes
WHERE indexrelid::regclass::text LIKE '%embedding%';

-- Check cache hit ratio for vector index
SELECT
    schemaname, indexrelname,
    idx_blks_hit, idx_blks_read,
    CASE WHEN idx_blks_hit + idx_blks_read > 0
        THEN round(100.0 * idx_blks_hit / (idx_blks_hit + idx_blks_read), 2)
        ELSE 100
    END AS cache_hit_pct
FROM pg_statio_user_indexes
WHERE indexrelname LIKE '%embedding%';
-- If cache_hit_pct < 99%: increase shared_buffers or prewarm
```

## 5. Quantization for Lower Memory

```sql
-- Use halfvec to halve storage and memory requirements
-- Slight accuracy reduction (~1-2% recall loss)

ALTER TABLE documents ADD COLUMN embedding_half halfvec(1536);
UPDATE documents SET embedding_half = embedding::halfvec;

CREATE INDEX ON documents USING hnsw (embedding_half halfvec_cosine_ops);

-- Or cast at query time:
SELECT * FROM documents ORDER BY embedding::halfvec <=> query_vec::halfvec LIMIT 10;
```

## References
- [pgvector Performance](https://github.com/pgvector/pgvector#performance)
- [PostgreSQL Tuning](https://www.postgresql.org/docs/current/runtime-config-resource.html)
