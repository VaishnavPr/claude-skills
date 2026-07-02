# Hybrid Search: Full-Text + Vector Similarity

**Impact: HIGH** -- Combining keyword and semantic search improves relevance using Reciprocal Rank Fusion

---

## 1. Schema for Hybrid Search

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content TEXT NOT NULL,
    -- Full-text search column (auto-updated via trigger or generated column)
    fts tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    -- Vector embedding
    embedding vector(1536),
    metadata JSONB DEFAULT '{}'
);

-- Indexes for both search types
CREATE INDEX idx_documents_fts ON documents USING GIN (fts);
CREATE INDEX idx_documents_embedding ON documents USING hnsw (embedding vector_cosine_ops);
```

## 2. Reciprocal Rank Fusion (RRF)

```sql
-- RRF combines rankings from different search methods
-- Formula: score = sum(1 / (k + rank_i)) for each search method
-- k = 60 is the standard constant

CREATE OR REPLACE FUNCTION hybrid_search(
    query_text TEXT,
    query_embedding vector(1536),
    match_count INTEGER DEFAULT 10,
    full_text_weight FLOAT DEFAULT 1.0,
    semantic_weight FLOAT DEFAULT 1.0,
    rrf_k INTEGER DEFAULT 60
)
RETURNS TABLE (
    id UUID,
    content TEXT,
    metadata JSONB,
    full_text_rank FLOAT,
    semantic_rank FLOAT,
    rrf_score FLOAT
)
LANGUAGE sql
AS $$
WITH full_text AS (
    SELECT id, content, metadata,
           ROW_NUMBER() OVER (ORDER BY ts_rank(fts, websearch_to_tsquery('english', query_text)) DESC) AS rank
    FROM documents
    WHERE fts @@ websearch_to_tsquery('english', query_text)
    LIMIT match_count * 2
),
semantic AS (
    SELECT id, content, metadata,
           ROW_NUMBER() OVER (ORDER BY embedding <=> query_embedding) AS rank
    FROM documents
    LIMIT match_count * 2
)
SELECT
    COALESCE(ft.id, s.id) AS id,
    COALESCE(ft.content, s.content) AS content,
    COALESCE(ft.metadata, s.metadata) AS metadata,
    COALESCE(1.0 / (rrf_k + ft.rank), 0) AS full_text_rank,
    COALESCE(1.0 / (rrf_k + s.rank), 0) AS semantic_rank,
    (COALESCE(full_text_weight / (rrf_k + ft.rank), 0) +
     COALESCE(semantic_weight / (rrf_k + s.rank), 0)) AS rrf_score
FROM full_text ft
FULL OUTER JOIN semantic s ON ft.id = s.id
ORDER BY rrf_score DESC
LIMIT match_count;
$$;
```

## 3. Usage

```sql
-- Equal weight to both search types
SELECT * FROM hybrid_search(
    'PostgreSQL indexing strategies',
    '[0.1, 0.2, ...]'::vector,
    10
);

-- Favor keyword matches (technical documentation)
SELECT * FROM hybrid_search(
    'CREATE INDEX CONCURRENTLY',
    '[0.1, 0.2, ...]'::vector,
    10,
    full_text_weight := 2.0,
    semantic_weight := 1.0
);

-- Favor semantic matches (natural language questions)
SELECT * FROM hybrid_search(
    'how do I make my database faster',
    '[0.1, 0.2, ...]'::vector,
    10,
    full_text_weight := 1.0,
    semantic_weight := 2.0
);
```

## 4. When to Use Hybrid Search

```
Keyword search (tsvector) alone:
  ✅ Exact term matching ("error code 5032")
  ✅ Technical documentation
  ❌ Misses synonyms and paraphrases

Semantic search (vector) alone:
  ✅ Natural language questions
  ✅ Concept matching across languages
  ❌ May miss exact terms, returns "similar but wrong" results

Hybrid (recommended for most use cases):
  ✅ Best of both worlds
  ✅ Keyword match boosts relevance for exact terms
  ✅ Semantic match captures conceptual similarity
```

## References
- [pgvector GitHub](https://github.com/pgvector/pgvector)
- [PostgreSQL Full-Text Search](https://www.postgresql.org/docs/current/textsearch.html)
- [Reciprocal Rank Fusion paper](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)
