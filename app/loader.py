"""PDF file -> LangChain Documents, keeping text and tables apart."""
from pathlib import Path

import pdfplumber
from langchain_core.documents import Document
from pdfplumber.utils.exceptions import PdfminerException


class PdfError(Exception):
    """The PDF cannot be used. The message is written for the user."""


def open_pdf(path: str | Path) -> pdfplumber.PDF:
    try:
        return pdfplumber.open(path)
    except PdfminerException as error:
        if "Password" in str(error):
            raise PdfError("This PDF is protected with a password.") from error
        raise PdfError("This file is damaged or is not a PDF.") from error


def clean(text: str) -> str:
    """Remove NUL characters. Some PDFs contain them and PostgreSQL rejects them."""
    return text.replace("\x00", "").strip()


def table_to_markdown(rows: list[list[str | None]]) -> str:
    """Turn table rows into Markdown. The first row is used as the header."""
    lines = []
    for row in rows:
        cells = [(cell or "").replace("\n", " ").replace("|", "\\|") for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    lines.insert(1, "|" + " --- |" * len(rows[0]))
    return "\n".join(lines)


def count_pages(path: str | Path) -> int:
    with open_pdf(path) as pdf:
        return len(pdf.pages)


def load_pdf(path: str | Path) -> list[Document]:
    """Return one text Document per page, plus one Document per table."""
    path = Path(path)
    documents = []

    with open_pdf(path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            tables = []
            rest_of_page = page
            for table in page.find_tables():
                rows = table.extract()
                if len(rows) < 2 or len(rows[0]) < 2:
                    continue  # a box drawn around text, not a real table
                tables.append(clean(table_to_markdown(rows)))
                # Cut the table out, so its words are not stored twice.
                rest_of_page = rest_of_page.outside_bbox(table.bbox)

            text = clean(rest_of_page.extract_text())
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
        raise PdfError("No text found in this PDF. It may be a scan.")
    return documents
