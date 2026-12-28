CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename    TEXT NOT NULL,
    file_hash   CHAR(64) NOT NULL UNIQUE,  -- SHA-256, detects repeat uploads
    page_count  INTEGER,
    status      TEXT NOT NULL DEFAULT 'processing'
                CHECK (status IN ('processing', 'ready', 'failed')),
    error       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id  UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index  INTEGER NOT NULL,
    page         INTEGER NOT NULL CHECK (page >= 1),
    type         TEXT NOT NULL CHECK (type IN ('text', 'table', 'image')),
    heading      TEXT,
    content      TEXT NOT NULL,
    embedding    VECTOR(1024) NOT NULL,
    UNIQUE (document_id, chunk_index)
);
