# HNSW Index for pgvector

**Impact: CRITICAL** -- HNSW indexes enable sub-millisecond approximate nearest neighbor search on millions of vectors

---

## 1. Creating an HNSW Index

```sql
-- Basic HNSW index with cosine distance
CREATE INDEX idx_documents_embedding ON documents
    USING hnsw (embedding vector_cosine_ops);

-- With tuning parameters
CREATE INDEX idx_documents_embedding ON documents
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
```

## 2. Operator Classes

```sql
-- Choose based on your distance metric:
-- Cosine distance (most common for text embeddings)
CREATE INDEX ON documents USING hnsw (embedding vector_cosine_ops);

-- L2 (Euclidean) distance
CREATE INDEX ON documents USING hnsw (embedding vector_l2_ops);

-- Inner product
CREATE INDEX ON documents USING hnsw (embedding vector_ip_ops);

-- Half-precision vectors
CREATE INDEX ON documents USING hnsw (embedding halfvec_cosine_ops);
```

## 3. Tuning Parameters

```sql
-- m: max connections per layer (default: 16)
--   Higher = better recall, more memory, slower builds
--   Range: 2-100, recommended: 16-64

-- ef_construction: search depth during build (default: 64)
--   Higher = better recall, slower index creation
--   Range: 4-1000, recommended: 64-256

-- For high recall (>99%):
CREATE INDEX ON documents USING hnsw (embedding vector_cosine_ops)
    WITH (m = 32, ef_construction = 256);

-- For fast builds (slightly lower recall):
CREATE INDEX ON documents USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
```

## 4. Search-Time Tuning

```sql
-- ef_search: controls recall vs speed trade-off at query time
-- Higher = better recall, slower queries
-- Default: 40

-- Increase for better recall
SET hnsw.ef_search = 100;
SELECT * FROM documents ORDER BY embedding <=> query_vec LIMIT 10;

-- Decrease for faster queries (lower recall)
SET hnsw.ef_search = 20;
SELECT * FROM documents ORDER BY embedding <=> query_vec LIMIT 10;

-- Rule of thumb: ef_search should be >= k (your LIMIT)
```

## 5. Index Build Considerations

```sql
-- HNSW index build is CPU and memory intensive
-- For large tables, increase maintenance_work_mem:
SET maintenance_work_mem = '2GB';

-- Monitor build progress (PostgreSQL 12+)
SELECT phase, tuples_done, tuples_total
FROM pg_stat_progress_create_index;

-- Build time estimates:
-- 100K vectors (1536d): ~1 minute
-- 1M vectors (1536d): ~15 minutes
-- 10M vectors (1536d): ~3 hours
```

## 6. When to Use HNSW vs IVFFlat

```
HNSW (recommended default):
  ✅ Better recall at same speed
  ✅ No training step needed
  ✅ Works well with any dataset size
  ❌ More memory during build
  ❌ Slower index creation

IVFFlat:
  ✅ Faster index creation
  ✅ Less memory during build
  ❌ Requires good list/probe tuning
  ❌ Lower recall without careful tuning
  ❌ Needs reindexing as data distribution changes
```

## References
- [pgvector HNSW](https://github.com/pgvector/pgvector#hnsw)
- [HNSW Paper](https://arxiv.org/abs/1603.09320)
