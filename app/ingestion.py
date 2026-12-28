"""Runs the indexing steps in order: load, chunk, embed, save."""
import hashlib
from pathlib import Path
from uuid import UUID

from langchain_core.embeddings import Embeddings

from app import store
from app.chunker import chunk_documents
from app.loader import count_pages, load_pdf


def ingest(path: str | Path, embeddings: Embeddings) -> tuple[UUID, bool]:
    """Index one PDF. Returns its id, and False if it was already indexed."""
    path = Path(path)
    file_hash = hashlib.sha256(path.read_bytes()).hexdigest()

    existing = store.find_document(file_hash)
    if existing and existing["status"] == "ready":
        return existing["id"], False

    document_id = store.start_document(path.name, file_hash)
    try:
        chunks = chunk_documents(load_pdf(path))
        vectors = embeddings.embed_documents([c.page_content for c in chunks])
        store.save_chunks(document_id, chunks, vectors, count_pages(path))
    except Exception as error:
        store.mark_failed(document_id, str(error))
        raise
    return document_id, True
