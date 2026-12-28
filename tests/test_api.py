"""API tests with a fake Voyage, a fake Claude and the test database."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from fpdf import FPDF
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from voyageai.error import RateLimitError

from app import main, store

PDF = Path("data/handbook.pdf").read_bytes()
UNKNOWN_ID = "00000000-0000-0000-0000-000000000000"


@pytest.fixture
def replies():
    """What the fake Claude will say. Tests add messages to this list."""
    return []


@pytest.fixture
def client(database, fake_embeddings, replies):
    claude = GenericFakeChatModel(messages=iter(lambda: replies.pop(0), None))
    main.app.dependency_overrides = {
        main.embedding_model: lambda: fake_embeddings,
        main.chat_model: lambda: claude,
    }
    with TestClient(main.app) as client:
        yield client
    main.app.dependency_overrides = {}


def upload(client, content=PDF, filename="handbook.pdf"):
    """The test client finishes background tasks before it returns."""
    return client.post("/documents", files={"file": (filename, content, "application/pdf")})


def test_upload_answers_at_once_and_indexes_in_the_background(client):
    response = upload(client)
    assert response.status_code == 202
    assert response.json()["status"] == "processing"

    document = client.get(f"/documents/{response.json()['id']}").json()
    assert (document["status"], document["page_count"]) == ("ready", 6)
    assert [d["filename"] for d in client.get("/documents").json()] == ["handbook.pdf"]


def test_same_file_is_not_indexed_again(client, fake_embeddings):
    first = upload(client)
    second = upload(client, filename="renamed.pdf")
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert fake_embeddings.calls == 1


def test_file_that_is_not_a_pdf_is_refused(client):
    assert upload(client, b"hello", "notes.pdf").status_code == 415
    assert client.get("/documents").json() == []


def test_file_that_is_too_large_is_refused(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_MB", 0)
    assert upload(client).status_code == 413


def locked_pdf():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_encryption(owner_password="owner", user_password="user")
    return bytes(pdf.output())


def empty_pdf():
    pdf = FPDF()
    pdf.add_page()
    return bytes(pdf.output())


@pytest.mark.parametrize("content, reason", [
    (b"%PDF-1.7 nonsense", "damaged"),
    (locked_pdf(), "password"),
    (empty_pdf(), "No text found"),
])
def test_unusable_pdf_fails_with_a_clear_reason(client, content, reason):
    document_id = upload(client, content).json()["id"]
    document = client.get(f"/documents/{document_id}").json()
    assert document["status"] == "failed"
    assert reason in document["error"]


def test_failed_upload_can_be_tried_again(client, fake_embeddings, monkeypatch):
    def busy(texts):
        raise RateLimitError("internal details")

    with monkeypatch.context() as patch:
        patch.setattr(fake_embeddings, "embed_documents", busy)
        document_id = upload(client).json()["id"]
    document = client.get(f"/documents/{document_id}").json()
    assert "busy" in document["error"]
    assert "internal" not in document["error"]

    assert upload(client).json()["id"] == document_id
    assert client.get(f"/documents/{document_id}").json()["status"] == "ready"


def test_documents_interrupted_by_a_restart_are_marked_failed(client):
    document_id, _ = store.start_document("a.pdf", "a" * 64)
    with TestClient(main.app):  # starts the app again
        document = client.get(f"/documents/{document_id}").json()
    assert document["status"] == "failed"


def test_delete(client):
    document_id = upload(client).json()["id"]
    assert client.delete(f"/documents/{document_id}").status_code == 204
    assert client.get(f"/documents/{document_id}").status_code == 404
    assert client.delete(f"/documents/{document_id}").status_code == 404


def test_ask_returns_the_answer_and_its_page(client, replies):
    upload(client)
    chunk = store.closest_chunks([1.0] * 1024, k=1)[0]
    replies.append(
        AIMessage(
            content=[{"type": "text", "text": "Yes.", "citations": [{"source": chunk.id}]}],
            response_metadata={"stop_reason": "end_turn"},
        )
    )
    response = client.post("/ask", json={"question": "May I?"})
    assert response.status_code == 200
    assert response.json()["answer"] == "Yes."
    [citation] = response.json()["citations"]
    assert citation["filename"] == "handbook.pdf"
    assert citation["page"] == chunk.metadata["page"]


def test_ask_without_documents(client):
    assert client.post("/ask", json={"question": "Hello?"}).status_code == 409


def test_ask_when_claude_gives_no_usable_answer(client, replies):
    upload(client)
    replies.append(AIMessage(content="", response_metadata={"stop_reason": "refusal"}))
    assert client.post("/ask", json={"question": "Hello?"}).status_code == 502


@pytest.mark.parametrize("body", [
    {}, {"question": "   "}, {"question": "x" * 1001},
    {"question": "ok", "k": 0}, {"question": "ok", "k": 11},
])
def test_invalid_questions_are_refused(client, body):
    assert client.post("/ask", json=body).status_code == 422


def test_only_the_frontend_may_call_the_api_from_a_browser(client):
    def allowed(origin):
        response = client.get("/documents", headers={"Origin": origin})
        return response.headers.get("access-control-allow-origin")

    assert allowed("http://localhost:5173") == "http://localhost:5173"
    assert allowed("https://example.com") is None
