"""These tests use a fake Voyage client, so they are free and work offline."""
from types import SimpleNamespace

import pytest
from voyageai.error import AuthenticationError, RateLimitError

from app.embeddings import VoyageEmbeddings


class FakeClient:
    def __init__(self, errors=()):
        self.errors = list(errors)
        self.calls = []

    def tokenize(self, texts, model):
        return [text.split() for text in texts]

    def embed(self, texts, **options):
        self.calls.append(options)
        if self.errors:
            raise self.errors.pop(0)
        return SimpleNamespace(embeddings=[[0.0] * options["output_dimension"] for _ in texts])


@pytest.fixture
def embeddings(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda seconds: None)  # do not really wait
    return VoyageEmbeddings(model="voyage-4", output_dimension=1024, api_key="test")


def test_chunks_and_questions_are_marked_differently(embeddings):
    embeddings._client = client = FakeClient()
    vectors = embeddings.embed_documents(["one", "two"])
    embeddings.embed_query("a question")
    assert [len(v) for v in vectors] == [1024, 1024]
    assert [call["input_type"] for call in client.calls] == ["document", "query"]


def test_rate_limit_is_retried(embeddings):
    embeddings._client = client = FakeClient(errors=[RateLimitError("busy")] * 2)
    assert len(embeddings.embed_query("a question")) == 1024
    assert len(client.calls) == 3


def test_wrong_key_is_not_retried(embeddings):
    embeddings._client = client = FakeClient(errors=[AuthenticationError("bad key")])
    with pytest.raises(AuthenticationError):
        embeddings.embed_query("a question")
    assert len(client.calls) == 1
