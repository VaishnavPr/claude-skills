# IVFFlat Index for pgvector

**Impact: HIGH** -- IVFFlat provides fast approximate search with faster index builds than HNSW

---

## 1. Creating an IVFFlat Index

```sql
-- IVFFlat requires data to already exist (it trains on the data)
-- DO NOT create on an empty table

-- Basic IVFFlat index
CREATE INDEX idx_documents_embedding ON documents
    USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);
```

## 2. Choosing the Number of Lists

```sql
-- lists: number of clusters (partitions) in the index
-- Rule of thumb:
--   rows < 1M:    lists = rows / 1000
--   rows >= 1M:   lists = sqrt(rows)

-- 100K rows → 100 lists
CREATE INDEX ON documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- 1M rows → 1000 lists
CREATE INDEX ON documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 1000);

-- 10M rows → ~3162 lists
CREATE INDEX ON documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 3162);
```

## 3. Search-Time Probes Tuning

```sql
-- probes: number of lists to search at query time (default: 1)
-- Higher probes = better recall, slower queries

-- Default (fast but low recall):
SET ivfflat.probes = 1;

-- Balanced:
SET ivfflat.probes = 10;

-- High recall:
SET ivfflat.probes = 50;

-- Rule of thumb: probes = sqrt(lists) for good recall
-- 100 lists → 10 probes
-- 1000 lists → ~32 probes
```

## 4. When to Reindex

```sql
-- IVFFlat clusters are fixed at creation time
-- If data distribution changes significantly, recall degrades
-- Reindex when:
--   - Table size doubles since last index
--   - Recall measurements drop below target

-- Reindex safely
REINDEX INDEX CONCURRENTLY idx_documents_embedding;
```

## 5. IVFFlat with Filters

```sql
-- For filtered queries, create a partial or multi-column approach

-- Option 1: Partition + separate indexes
CREATE INDEX ON documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)
    WHERE category = 'technical';

-- Option 2: Filter after ANN search (over-fetch and filter)
SET ivfflat.probes = 20;
SELECT * FROM documents
WHERE category = 'technical'
ORDER BY embedding <=> query_vec
LIMIT 10;
-- pgvector applies the filter but may need to scan more lists
```

## References
- [pgvector IVFFlat](https://github.com/pgvector/pgvector#ivfflat)
