import pytest

from app import store
from app.ingestion import ingest

PDF = "data/handbook.pdf"


def read(sql):
    with store.connect() as db:
        return db.execute(sql).fetchall()


def test_chunks_are_saved_with_their_pages(database, fake_embeddings):
    document_id, is_new = ingest(PDF, fake_embeddings)
    assert is_new
    [document] = read("SELECT * FROM documents")
    assert (document["status"], document["page_count"]) == ("ready", 6)
    chunks = read("SELECT * FROM chunks ORDER BY chunk_index")
    assert len(chunks) == 10
    assert all(chunk["document_id"] == document_id for chunk in chunks)
    assert (chunks[-1]["page"], chunks[-1]["type"]) == (6, "table")


def test_same_pdf_is_embedded_only_once(database, fake_embeddings):
    first_id, _ = ingest(PDF, fake_embeddings)
    second_id, is_new = ingest(PDF, fake_embeddings)
    assert second_id == first_id
    assert not is_new
    assert fake_embeddings.calls == 1


def test_failure_saves_no_chunks_and_can_be_retried(database, fake_embeddings, monkeypatch):
    good = fake_embeddings.embed_documents
    # The last vector has the wrong size, so the database rejects that row.
    monkeypatch.setattr(fake_embeddings, "embed_documents", lambda t: good(t)[:-1] + [[1.0]])
    with pytest.raises(Exception, match="dimensions"):
        ingest(PDF, fake_embeddings)
    assert read("SELECT * FROM chunks") == []
    [document] = read("SELECT * FROM documents")
    assert document["status"] == "failed"
    assert "dimensions" not in document["error"]  # internal details stay out of it

    monkeypatch.setattr(fake_embeddings, "embed_documents", good)
    document_id, is_new = ingest(PDF, fake_embeddings)
    assert is_new and document_id == document["id"]
    assert len(read("SELECT * FROM chunks")) == 10


def test_deleting_a_document_deletes_its_chunks(database, fake_embeddings):
    document_id, _ = ingest(PDF, fake_embeddings)
    store.delete_document(document_id)
    assert read("SELECT * FROM chunks") == []
