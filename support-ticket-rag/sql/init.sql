CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id VARCHAR(50) PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) NOT NULL,
    clean_subject TEXT NOT NULL,
    clean_body TEXT NOT NULL,
    embedding vector(384)
);

CREATE INDEX IF NOT EXISTS tickets_embedding_idx
ON support_tickets USING hnsw (embedding vector_cosine_ops);