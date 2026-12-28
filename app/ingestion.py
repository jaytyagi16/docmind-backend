"""Runs the indexing steps in order: load, chunk, embed, save."""
import hashlib
from pathlib import Path
from uuid import UUID

from langchain_core.embeddings import Embeddings
from voyageai.error import RateLimitError

from app import store
from app.chunker import chunk_documents
from app.loader import PdfError, count_pages, load_pdf


def file_hash(content: bytes) -> str:
    """The same content always gives the same hash, whatever the file is called."""
    return hashlib.sha256(content).hexdigest()


def message_for_user(error: Exception) -> str:
    """Explain a failure without showing internal details."""
    if isinstance(error, PdfError):
        return str(error)
    if isinstance(error, RateLimitError):
        return "The embedding service is busy. Wait a minute and upload the file again."
    return "Something went wrong while indexing. Upload the file again."


def index_document(document_id: UUID, path: str | Path, embeddings: Embeddings) -> None:
    """Index a PDF that store.start_document() has registered."""
    try:
        chunks = chunk_documents(load_pdf(path))
        vectors = embeddings.embed_documents([c.page_content for c in chunks])
        store.save_chunks(document_id, chunks, vectors, count_pages(path))
    except Exception as error:
        store.mark_failed(document_id, message_for_user(error))
        raise


def ingest(path: str | Path, embeddings: Embeddings) -> tuple[UUID, bool]:
    """Register and index one PDF. Returns its id, and False if it was already there."""
    path = Path(path)
    document_id, needs_indexing = store.start_document(path.name, file_hash(path.read_bytes()))
    if needs_indexing:
        index_document(document_id, path, embeddings)
    return document_id, needs_indexing
