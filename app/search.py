"""Question -> the chunks closest in meaning."""
from uuid import UUID

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from app import store
from app.config import TOP_K


def search(
    question: str,
    embeddings: Embeddings,
    k: int = TOP_K,
    document_ids: list[UUID] | None = None,
) -> list[Document]:
    vector = embeddings.embed_query(question)
    return store.closest_chunks(vector, k, document_ids)
