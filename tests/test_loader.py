from app.loader import load_pdf, table_to_markdown


def test_every_document_has_source_page_and_type():
    documents = load_pdf("data/handbook.pdf")
    assert {d.metadata["page"] for d in documents} == {1, 2, 3, 4, 5, 6}
    assert all(d.metadata["source"] == "handbook.pdf" for d in documents)
    assert [d.metadata["type"] for d in documents].count("table") == 1


def test_table_is_separate_from_the_page_text():
    text, table = [d for d in load_pdf("data/handbook.pdf") if d.metadata["page"] == 6]
    assert "| Berlin | 190 dollars | 65 dollars |" in table.page_content
    assert "Berlin" not in text.page_content
    assert "finance team" in text.page_content


def test_markdown_handles_empty_cells_and_line_breaks():
    assert table_to_markdown([["City", "Limit"], ["New\nYork", None]]) == (
        "| City | Limit |\n| --- | --- |\n| New York |  |"
    )
