"""Shared test helpers. Database tests use their own database, docmind_test,
so they never touch your indexed documents."""
import psycopg
import pytest
from langchain_core.embeddings import Embeddings

from app import store

SERVER = "postgresql://docmind:docmind@localhost:5432"


class FakeEmbeddings(Embeddings):
    """Counts calls and returns simple vectors, so tests do not call Voyage."""

    def __init__(self):
        self.calls = 0

    def embed_documents(self, texts):
        self.calls += 1
        return [[float(i + 1)] * 1024 for i in range(len(texts))]

    def embed_query(self, text):
        return [1.0] * 1024


@pytest.fixture
def fake_embeddings():
    return FakeEmbeddings()


@pytest.fixture(scope="session")
def test_database():
    try:
        with psycopg.connect(f"{SERVER}/docmind", autocommit=True, connect_timeout=3) as db:
            if not db.execute("SELECT 1 FROM pg_database WHERE datname = 'docmind_test'").fetchone():
                db.execute("CREATE DATABASE docmind_test")
    except psycopg.OperationalError:
        pytest.skip("PostgreSQL is not running. Start it with: docker compose up -d --wait")
    return f"{SERVER}/docmind_test"


@pytest.fixture
def database(test_database, monkeypatch):
    """An empty test database."""
    monkeypatch.setattr(store, "DATABASE_URL", test_database)
    store.create_tables()
    with store.connect() as db:
        db.execute("TRUNCATE documents CASCADE")
