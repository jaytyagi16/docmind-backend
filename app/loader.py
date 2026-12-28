"""PDF file -> LangChain Documents, keeping text and tables apart."""
from pathlib import Path

import pdfplumber
from langchain_core.documents import Document


def table_to_markdown(rows: list[list[str | None]]) -> str:
    """Turn table rows into Markdown. The first row is used as the header."""
    lines = []
    for row in rows:
        cells = [(cell or "").replace("\n", " ").replace("|", "\\|") for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    lines.insert(1, "|" + " --- |" * len(rows[0]))
    return "\n".join(lines)


def count_pages(path: str | Path) -> int:
    with pdfplumber.open(path) as pdf:
        return len(pdf.pages)


def load_pdf(path: str | Path) -> list[Document]:
    """Return one text Document per page, plus one Document per table."""
    path = Path(path)
    documents = []

    with pdfplumber.open(path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            tables = []
            rest_of_page = page
            for table in page.find_tables():
                rows = table.extract()
                if len(rows) < 2 or len(rows[0]) < 2:
                    continue  # a box drawn around text, not a real table
                tables.append(table_to_markdown(rows))
                # Cut the table out, so its words are not stored twice.
                rest_of_page = rest_of_page.outside_bbox(table.bbox)

            text = rest_of_page.extract_text().strip()
            if text:
                documents.append(
                    Document(
                        page_content=text,
                        metadata={"source": path.name, "page": number, "type": "text"},
                    )
                )
            for table_text in tables:
                documents.append(
                    Document(
                        page_content=table_text,
                        metadata={"source": path.name, "page": number, "type": "table"},
                    )
                )

    if not documents:
        raise ValueError(f"No text found in {path.name}. Is it a scanned PDF?")
    return documents
