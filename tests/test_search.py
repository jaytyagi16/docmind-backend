import pytest
from langchain_core.documents import Document

from app import store
from app.search import search


def vector(*start):
    """A 1024-number vector that begins with the given numbers."""
    return [*start, *[0.0] * (1024 - len(start))]


def save(filename, *vectors):
    """Save a document with one chunk per vector. The chunk for vector n is on page n."""
    document_id, _ = store.start_document(filename, filename.ljust(64, "0"))
    chunks = [
        Document(
            page_content=f"{filename} chunk {i}",
            metadata={"chunk_index": i, "page": i + 1, "type": "text"},
        )
        for i in range(len(vectors))
    ]
    store.save_chunks(document_id, chunks, list(vectors), page_count=len(vectors))
    return document_id


@pytest.fixture
def two_documents(database):
    return save("a.pdf", vector(0, 1), vector(1, 1), vector(1, 0)), save("b.pdf", vector(1, 0.1))


def test_closest_chunk_comes_first(two_documents):
    results = store.closest_chunks(vector(1, 0), k=3)
    assert [r.page_content for r in results] == ["a.pdf chunk 2", "b.pdf chunk 0", "a.pdf chunk 1"]
    assert results[0].metadata["distance"] == pytest.approx(0)
    assert (results[0].metadata["source"], results[0].metadata["page"]) == ("a.pdf", 3)


def test_search_can_be_limited_to_some_documents(two_documents):
    _, b = two_documents
    results = store.closest_chunks(vector(1, 0), k=4, document_ids=[b])
    assert [r.metadata["source"] for r in results] == ["b.pdf"]


def test_only_ready_documents_are_searched(two_documents):
    a, _ = two_documents
    store.mark_failed(a, "test")
    results = store.closest_chunks(vector(1, 0), k=4)
    assert [r.metadata["source"] for r in results] == ["b.pdf"]


def test_search_embeds_the_question(two_documents, fake_embeddings, monkeypatch):
    monkeypatch.setattr(fake_embeddings, "embed_query", lambda text: vector(0, 1))
    [result] = search("any question", fake_embeddings, k=1)
    assert result.page_content == "a.pdf chunk 0"
