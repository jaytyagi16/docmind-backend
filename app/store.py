"""Save chunks in ChromaDB and search them by meaning."""
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings


def open_store(embeddings: Embeddings, directory: str = "chroma_db") -> Chroma:
    return Chroma(
        collection_name="docmind",
        embedding_function=embeddings,
        persist_directory=directory,
        collection_configuration={"hnsw": {"space": "cosine"}},
    )


def index_chunks(store: Chroma, chunks: list[Document]) -> None:
    """Add one PDF's chunks, replacing whatever was stored for that PDF."""
    source = chunks[0].metadata["source"]
    old_ids = store.get(where={"source": source})["ids"]
    if old_ids:
        store.delete(ids=old_ids)
    store.add_documents(chunks, ids=[f"{source}:{i}" for i in range(len(chunks))])


def search(store: Chroma, question: str, k: int = 4) -> list[tuple[Document, float]]:
    """Return the k closest chunks with their cosine distance (lower = closer)."""
    return store.similarity_search_with_score(question, k=k)
