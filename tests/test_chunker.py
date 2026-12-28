import pytest
from langchain_core.documents import Document

from app.chunker import chunk_documents, split_table
from app.loader import load_pdf

TABLE = "| City | Limit |\n| --- | --- |\n| London | 240 |\n| Berlin | 190 |\n| Mumbai | 150 |"


@pytest.fixture(scope="module")
def documents():
    return load_pdf("data/handbook.pdf")


def test_text_chunks_respect_the_size_and_keep_the_page(documents):
    chunks = chunk_documents(documents, chunk_size=200, chunk_overlap=40)
    text_chunks = [c for c in chunks if c.metadata["type"] == "text"]
    assert all(len(c.page_content) <= 200 for c in text_chunks)
    assert {c.metadata["page"] for c in chunks} == {1, 2, 3, 4, 5, 6}


def test_no_chunk_is_longer_than_500_by_default(documents):
    assert max(len(c.page_content) for c in chunk_documents(documents)) <= 500


def test_chunks_are_numbered_in_order(documents):
    chunks = chunk_documents(documents, chunk_size=200, chunk_overlap=40)
    assert [c.metadata["chunk_index"] for c in chunks] == list(range(len(chunks)))


def test_text_is_cut_at_the_end_of_a_sentence():
    text = "The first sentence is\nprinted on two lines. The second one is short."
    document = Document(page_content=text, metadata={"page": 1, "type": "text"})
    chunks = chunk_documents([document], chunk_size=50, chunk_overlap=0)
    assert [c.page_content for c in chunks] == [
        "The first sentence is\nprinted on two lines.",
        "The second one is short.",
    ]


def test_small_table_stays_whole():
    assert split_table(TABLE) == [TABLE]


def test_split_table_repeats_the_header_and_loses_no_rows():
    parts = split_table(TABLE, max_size=65)
    assert len(parts) == 2
    assert all(part.startswith("| City | Limit |\n| --- | --- |\n") for part in parts)
    assert all(len(part) <= 65 for part in parts)
    rows = [row for part in parts for row in part.split("\n")[2:]]
    assert rows == TABLE.split("\n")[2:]


def test_row_longer_than_the_limit_is_kept_whole():
    parts = split_table(TABLE, max_size=10)
    assert len(parts) == 3
    assert parts[0].endswith("| London | 240 |")
