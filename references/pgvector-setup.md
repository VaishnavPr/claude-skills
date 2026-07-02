# pgvector Setup and Data Types

**Impact: CRITICAL** -- pgvector adds native vector similarity search to PostgreSQL without a separate database

---

## 1. Installation

```sql
-- Install the extension (requires pgvector installed on the server)
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify installation
SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';
```

## 2. Vector Data Types

```sql
-- vector: full-precision float4 (32-bit) vectors
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content TEXT NOT NULL,
    embedding vector(1536)  -- OpenAI text-embedding-3-small dimension
);

-- halfvec: half-precision float2 (16-bit) vectors — 2x less storage
CREATE TABLE documents_compact (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content TEXT NOT NULL,
    embedding halfvec(1536)  -- Half the storage of vector
);

-- sparsevec: sparse vectors for high-dimensional data
CREATE TABLE sparse_features (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    features sparsevec(10000)  -- Only stores non-zero values
);
```

## 3. Common Embedding Dimensions

| Model | Dimensions | Type Recommendation |
|-------|-----------|---------------------|
| OpenAI text-embedding-3-small | 1536 | vector(1536) |
| OpenAI text-embedding-3-large | 3072 | halfvec(3072) |
| Cohere embed-v3 | 1024 | vector(1024) |
| BGE-small-en | 384 | vector(384) |
| all-MiniLM-L6-v2 | 384 | vector(384) |

## 4. Distance Operators

```sql
-- L2 (Euclidean) distance: <->
SELECT * FROM documents ORDER BY embedding <-> '[0.1, 0.2, ...]'::vector LIMIT 10;

-- Cosine distance: <=>  (most common for text embeddings)
SELECT * FROM documents ORDER BY embedding <=> '[0.1, 0.2, ...]'::vector LIMIT 10;

-- Inner product (negative): <#>
SELECT * FROM documents ORDER BY embedding <#> '[0.1, 0.2, ...]'::vector LIMIT 10;

-- L1 (Manhattan) distance: <+>  (pgvector 0.7+)
SELECT * FROM documents ORDER BY embedding <+> '[0.1, 0.2, ...]'::vector LIMIT 10;
```

## 5. Basic Operations

```sql
-- Insert a vector
INSERT INTO documents (content, embedding)
VALUES ('Hello world', '[0.1, 0.2, 0.3, ...]'::vector);

-- Bulk insert
INSERT INTO documents (content, embedding)
SELECT content, embedding::vector FROM staging_documents;

-- Find k-nearest neighbors
SELECT id, content, embedding <=> query_embedding AS distance
FROM documents
ORDER BY embedding <=> query_embedding
LIMIT 10;
```

## References
- [pgvector GitHub](https://github.com/pgvector/pgvector)
- [PostgreSQL Extensions](https://www.postgresql.org/docs/current/sql-createextension.html)
