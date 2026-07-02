# Semantic Search with pgvector

**Impact: HIGH** -- Native PostgreSQL semantic search eliminates the need for external vector databases

---

## 1. Basic Semantic Search Function

```sql
CREATE OR REPLACE FUNCTION match_documents(
    query_embedding vector(1536),
    match_threshold FLOAT DEFAULT 0.78,
    match_count INTEGER DEFAULT 10
)
RETURNS TABLE (
    id UUID,
    content TEXT,
    metadata JSONB,
    similarity FLOAT
)
LANGUAGE sql
SECURITY INVOKER  -- Respects RLS policies of the calling user
AS $$
    SELECT
        id,
        content,
        metadata,
        1 - (embedding <=> query_embedding) AS similarity
    FROM documents
    WHERE 1 - (embedding <=> query_embedding) > match_threshold
    ORDER BY embedding <=> query_embedding
    LIMIT match_count;
$$;
```

## 2. Search with Metadata Filters

```sql
-- Filter by metadata before vector search
CREATE OR REPLACE FUNCTION match_documents_filtered(
    query_embedding vector(1536),
    filter_metadata JSONB DEFAULT '{}',
    match_count INTEGER DEFAULT 10
)
RETURNS TABLE (
    id UUID,
    content TEXT,
    metadata JSONB,
    similarity FLOAT
)
LANGUAGE sql
SECURITY INVOKER
AS $$
    SELECT
        id,
        content,
        metadata,
        1 - (embedding <=> query_embedding) AS similarity
    FROM documents
    WHERE (filter_metadata = '{}' OR metadata @> filter_metadata)
    ORDER BY embedding <=> query_embedding
    LIMIT match_count;
$$;

-- Usage: search only within "engineering" category
SELECT * FROM match_documents_filtered(
    '[0.1, 0.2, ...]'::vector,
    '{"category": "engineering"}'::jsonb,
    5
);
```

## 3. RLS-Aware Semantic Search

```sql
-- With RLS enabled, SECURITY INVOKER functions automatically filter results
-- based on the caller's row-level security policies

ALTER TABLE documents ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON documents
    FOR SELECT
    USING (tenant_id = (SELECT current_setting('app.current_tenant_id')::uuid));

-- match_documents (SECURITY INVOKER) now only returns
-- documents belonging to the current tenant
SET app.current_tenant_id = 'tenant-abc';
SELECT * FROM match_documents('[0.1, 0.2, ...]'::vector, 0.78, 10);
-- Only returns tenant-abc's documents
```

## 4. Distance Threshold Selection

```sql
-- Cosine similarity thresholds (1 - cosine distance):
-- > 0.9:  Very similar (near-duplicates)
-- > 0.8:  Highly relevant
-- > 0.7:  Relevant (good starting point)
-- > 0.5:  Loosely related
-- < 0.5:  Probably not relevant

-- Adjust threshold based on your use case:
-- Strict (deduplication): match_threshold = 0.92
-- Standard (search):     match_threshold = 0.78
-- Broad (exploration):   match_threshold = 0.60
```

## 5. Application-Level Search

```python
def semantic_search(conn, openai_client, query: str, limit: int = 10, threshold: float = 0.78):
    """Semantic search using pgvector."""

    # Generate query embedding
    response = openai_client.embeddings.create(
        model="text-embedding-3-small",
        input=query
    )
    query_embedding = response.data[0].embedding

    # Search
    results = conn.execute("""
        SELECT id, content, metadata,
               1 - (embedding <=> %s::vector) AS similarity
        FROM documents
        WHERE 1 - (embedding <=> %s::vector) > %s
        ORDER BY embedding <=> %s::vector
        LIMIT %s
    """, [query_embedding, query_embedding, threshold, query_embedding, limit]).fetchall()

    return results
```

## References
- [pgvector GitHub](https://github.com/pgvector/pgvector)
- [PostgreSQL Functions](https://www.postgresql.org/docs/current/sql-createfunction.html)
