import pytest

from app.embeddings import LocalEmbeddings
from app.ingest import split_pages
from app.loader import load_pdf
from app.store import index_chunks, open_store, search


@pytest.fixture(scope="module")
def pages():
    return load_pdf("data/handbook.pdf")


@pytest.fixture(scope="module")
def store(pages, tmp_path_factory):
    store = open_store(LocalEmbeddings(), str(tmp_path_factory.mktemp("chroma")))
    index_chunks(store, split_pages(pages))
    return store


def test_chunks_respect_size_and_keep_page(pages):
    chunks = split_pages(pages, chunk_size=300, chunk_overlap=50)
    assert all(len(c.page_content) <= 300 for c in chunks)
    assert {c.metadata["page"] for c in chunks} == {1, 2, 3, 4, 5, 6}


def test_reindexing_replaces_old_chunks(store, pages):
    index_chunks(store, split_pages(pages, chunk_size=200, chunk_overlap=20))
    chunks = split_pages(pages)
    index_chunks(store, chunks)
    assert len(store.get()["ids"]) == len(chunks)


@pytest.mark.parametrize("question, page", [
    ("How many vacation days do I get?", 2),
    ("Which flights must be booked in economy class?", 3),
    ("My laptop was stolen, what should I do?", 4),
    ("How much notice does a manager give?", 5),
])
def test_top_result_is_the_right_page(store, question, page):
    assert search(store, question, k=1)[0][0].metadata["page"] == page
