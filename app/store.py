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
