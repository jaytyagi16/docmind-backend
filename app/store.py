"""Everything that reads or writes the database."""
from pathlib import Path
from uuid import UUID

import psycopg
from langchain_core.documents import Document
from psycopg.rows import dict_row

from app.config import DATABASE_URL

SCHEMA = Path(__file__).parent.parent / "db" / "schema.sql"


def connect() -> psycopg.Connection:
    """Open a connection. Used as `with connect() as db:`, it saves everything
    at the end of the block, or nothing at all if an error happens inside it."""
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def create_tables() -> None:
    """Create the tables if they do not exist yet."""
    with connect() as db:
        db.execute(SCHEMA.read_text())


def find_document(file_hash: str) -> dict | None:
    with connect() as db:
        return db.execute(
            "SELECT id, filename, status FROM documents WHERE file_hash = %s", [file_hash]
        ).fetchone()


def start_document(filename: str, file_hash: str) -> UUID:
    """Add a document with status 'processing', or restart one that did not finish."""
    with connect() as db:
        row = db.execute(
            """
            INSERT INTO documents (filename, file_hash) VALUES (%s, %s)
            ON CONFLICT (file_hash) DO UPDATE SET status = 'processing', error = NULL
            RETURNING id
            """,
            [filename, file_hash],
        ).fetchone()
        return row["id"]


def save_chunks(
    document_id: UUID, chunks: list[Document], vectors: list[list[float]], page_count: int
) -> None:
    """Save all chunks and mark the document 'ready', or change nothing."""
    rows = [
        (
            document_id,
            chunk.metadata["chunk_index"],
            chunk.metadata["page"],
            chunk.metadata["type"],
            chunk.page_content,
            str(vector),  # pgvector reads vectors written as "[0.1, 0.2, ...]"
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]
    with connect() as db:
        db.execute("DELETE FROM chunks WHERE document_id = %s", [document_id])
        db.cursor().executemany(
            """
            INSERT INTO chunks (document_id, chunk_index, page, type, content, embedding)
            VALUES (%s, %s, %s, %s, %s, %s::vector)
            """,
            rows,
        )
        db.execute(
            "UPDATE documents SET status = 'ready', page_count = %s WHERE id = %s",
            [page_count, document_id],
        )


def closest_chunks(
    vector: list[float], k: int, document_ids: list[UUID] | None = None
) -> list[Document]:
    """Return the k chunks closest to the vector, closest first.

    `<=>` is pgvector's cosine distance: 0 means the same direction, so lower is closer.
    document_ids limits the search to those PDFs; None searches all of them.
    """
    with connect() as db:
        rows = db.execute(
            """
            SELECT c.id, c.document_id, d.filename, c.page, c.type, c.content,
                   c.embedding <=> %(vector)s::vector AS distance
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.status = 'ready'
              AND (%(ids)s::uuid[] IS NULL OR c.document_id = ANY(%(ids)s::uuid[]))
            ORDER BY distance
            LIMIT %(k)s
            """,
            {"vector": str(vector), "ids": document_ids, "k": k},
        ).fetchall()

    return [
        Document(
            id=str(row["id"]),
            page_content=row["content"],
            metadata={
                "document_id": row["document_id"],
                "source": row["filename"],
                "page": row["page"],
                "type": row["type"],
                "distance": row["distance"],
            },
        )
        for row in rows
    ]


def mark_failed(document_id: UUID, error: str) -> None:
    with connect() as db:
        db.execute(
            "UPDATE documents SET status = 'failed', error = %s WHERE id = %s",
            [error, document_id],
        )


def delete_document(document_id: UUID) -> None:
    """Delete a document. The database deletes its chunks with it."""
    with connect() as db:
        db.execute("DELETE FROM documents WHERE id = %s", [document_id])
