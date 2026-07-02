# Embedding Generation Patterns

**Impact: MEDIUM** -- Efficient embedding generation handles scale and keeps vectors in sync with content

---

## 1. Async Trigger-Based Generation

```sql
-- Queue rows for embedding generation when content changes
CREATE TABLE embedding_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    table_name TEXT NOT NULL,
    record_id UUID NOT NULL,
    content TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    processed_at TIMESTAMPTZ
);

CREATE INDEX idx_embedding_queue_pending ON embedding_queue(created_at)
    WHERE status = 'pending';

-- Trigger: queue embedding generation on insert/update
CREATE OR REPLACE FUNCTION queue_embedding_generation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO embedding_queue (table_name, record_id, content)
    VALUES (TG_TABLE_NAME, NEW.id, NEW.content);
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_documents_embed
    AFTER INSERT OR UPDATE OF content ON documents
    FOR EACH ROW
    EXECUTE FUNCTION queue_embedding_generation();
```

## 2. Batch Embedding Worker

```python
import openai

def process_embedding_queue(conn, batch_size: int = 100):
    """Process pending embeddings in batches."""

    with conn.transaction():
        # Claim a batch using SKIP LOCKED
        rows = conn.execute("""
            WITH claimed AS (
                SELECT id, table_name, record_id, content
                FROM embedding_queue
                WHERE status = 'pending'
                ORDER BY created_at
                LIMIT %s
                FOR UPDATE SKIP LOCKED
            )
            UPDATE embedding_queue SET status = 'processing'
            FROM claimed
            WHERE embedding_queue.id = claimed.id
            RETURNING claimed.*
        """, [batch_size]).fetchall()

    if not rows:
        return 0

    # Batch embed (OpenAI supports up to 2048 inputs per request)
    texts = [row['content'] for row in rows]
    response = openai.embeddings.create(
        model="text-embedding-3-small",
        input=texts
    )

    # Update vectors and mark complete
    with conn.transaction():
        for row, emb_data in zip(rows, response.data):
            conn.execute("""
                UPDATE documents SET embedding = %s::vector
                WHERE id = %s
            """, [emb_data.embedding, row['record_id']])

            conn.execute("""
                UPDATE embedding_queue SET status = 'completed', processed_at = now()
                WHERE id = %s
            """, [row['id']])

    return len(rows)
```

## 3. Model Selection Guide

| Model | Dimensions | Quality | Speed | Cost |
|-------|-----------|---------|-------|------|
| text-embedding-3-small | 1536 | Good | Fast | Low |
| text-embedding-3-large | 3072 | Best | Medium | Medium |
| Cohere embed-v3 | 1024 | Good | Fast | Low |
| BGE-small-en (local) | 384 | Fair | Very fast | Free |
| all-MiniLM-L6-v2 (local) | 384 | Fair | Very fast | Free |

## 4. Handling Model Changes

```sql
-- When switching embedding models, you must re-embed all content
-- Different models produce incompatible vector spaces

-- Step 1: Add new column for new model's embeddings
ALTER TABLE documents ADD COLUMN embedding_v2 vector(1024);

-- Step 2: Backfill new embeddings (use batch worker)
-- Step 3: Create new index
CREATE INDEX idx_docs_embedding_v2 ON documents
    USING hnsw (embedding_v2 vector_cosine_ops);

-- Step 4: Update application to use new column
-- Step 5: Drop old column and index
ALTER TABLE documents DROP COLUMN embedding;
ALTER TABLE documents RENAME COLUMN embedding_v2 TO embedding;
```

## 5. Rate Limiting and Error Handling

```python
import time
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
def generate_embeddings_with_retry(texts: list[str]) -> list[list[float]]:
    """Generate embeddings with retry and rate limit handling."""
    response = openai.embeddings.create(
        model="text-embedding-3-small",
        input=texts
    )
    return [d.embedding for d in response.data]

def process_large_dataset(conn, texts: list[str], batch_size: int = 100):
    """Process large datasets with rate limiting."""
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        embeddings = generate_embeddings_with_retry(batch)
        # Store embeddings...
        time.sleep(0.1)  # Rate limit buffer
```

## References
- [OpenAI Embeddings API](https://platform.openai.com/docs/guides/embeddings)
- [pgvector GitHub](https://github.com/pgvector/pgvector)
