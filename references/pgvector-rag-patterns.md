# RAG Patterns with pgvector

**Impact: HIGH** -- Retrieval-Augmented Generation using PostgreSQL for document storage and similarity search

---

## 1. Document Chunking Schema

```sql
-- Parent documents table
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    source_url TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Chunks with embeddings
CREATE TABLE document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER,
    embedding vector(1536),
    metadata JSONB DEFAULT '{}',
    UNIQUE (document_id, chunk_index)
);

CREATE INDEX idx_chunks_embedding ON document_chunks
    USING hnsw (embedding vector_cosine_ops);
CREATE INDEX idx_chunks_document ON document_chunks(document_id);
```

## 2. Match Document Chunks Function

```sql
CREATE OR REPLACE FUNCTION match_document_chunks(
    query_embedding vector(1536),
    match_count INTEGER DEFAULT 10,
    filter JSONB DEFAULT '{}'
)
RETURNS TABLE (
    id UUID,
    document_id UUID,
    content TEXT,
    metadata JSONB,
    similarity FLOAT
)
LANGUAGE plpgsql
SECURITY INVOKER  -- Respects RLS policies of the calling user
AS $$
BEGIN
    RETURN QUERY
    SELECT
        dc.id,
        dc.document_id,
        dc.content,
        dc.metadata,
        1 - (dc.embedding <=> query_embedding) AS similarity
    FROM document_chunks dc
    WHERE (filter = '{}' OR dc.metadata @> filter)
    ORDER BY dc.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;

-- Usage:
SELECT * FROM match_document_chunks(
    '[0.1, 0.2, ...]'::vector,
    5,
    '{"source": "docs"}'::jsonb
);
```

## 3. Chunking Strategies

```python
def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks by token count (approximate)."""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = ' '.join(words[start:end])
        chunks.append(chunk)
        start = end - overlap  # Overlap for context continuity
    return chunks

# Recommended chunk sizes:
# - Code documentation: 300-500 tokens
# - Long-form text: 500-1000 tokens
# - Q&A / FAQ: one chunk per Q&A pair
```

## 4. Ingestion Pipeline

```python
import openai

def ingest_document(conn, doc_id, title, content, source_url=None):
    """Chunk, embed, and store a document."""
    chunks = chunk_text(content)

    # Batch embed all chunks
    response = openai.embeddings.create(
        model="text-embedding-3-small",
        input=chunks
    )

    with conn.transaction():
        conn.execute(
            "INSERT INTO documents (id, title, source_url) VALUES (%s, %s, %s)",
            [doc_id, title, source_url]
        )

        for i, (chunk, emb_data) in enumerate(zip(chunks, response.data)):
            conn.execute("""
                INSERT INTO document_chunks (document_id, chunk_index, content, embedding, token_count)
                VALUES (%s, %s, %s, %s, %s)
            """, [doc_id, i, chunk, emb_data.embedding, len(chunk.split())])
```

## 5. RAG Query Pipeline

```python
def rag_query(conn, openai_client, question: str, top_k: int = 5) -> str:
    """Full RAG pipeline: embed question → retrieve chunks → generate answer."""

    # 1. Embed the question
    response = openai_client.embeddings.create(
        model="text-embedding-3-small",
        input=question
    )
    query_embedding = response.data[0].embedding

    # 2. Retrieve relevant chunks
    chunks = conn.execute("""
        SELECT content, 1 - (embedding <=> %s::vector) AS similarity
        FROM document_chunks
        ORDER BY embedding <=> %s::vector
        LIMIT %s
    """, [query_embedding, query_embedding, top_k]).fetchall()

    context = "\n\n---\n\n".join(c['content'] for c in chunks)

    # 3. Generate answer with context
    answer = openai_client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": f"Answer based on this context:\n\n{context}"},
            {"role": "user", "content": question}
        ]
    )
    return answer.choices[0].message.content
```

## References
- [pgvector GitHub](https://github.com/pgvector/pgvector)
- [OpenAI Embeddings](https://platform.openai.com/docs/guides/embeddings)
