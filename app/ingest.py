"""PDF -> pages -> chunks. Every chunk remembers which page it came from."""
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader


def load_pdf(path: str | Path) -> list[Document]:
    """Return one LangChain Document per page that contains text."""
    path = Path(path)
    pages = []
    for number, page in enumerate(PdfReader(path).pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(
                Document(page_content=text, metadata={"source": path.name, "page": number})
            )
    if not pages:
        raise ValueError(f"No text found in {path.name}. Is it a scanned PDF?")
    return pages


def split_pages(
    pages: list[Document], chunk_size: int = 500, chunk_overlap: int = 80
) -> list[Document]:
    """Split pages into chunks (sizes are in characters).

    Pages are split one at a time, so a chunk never crosses a page boundary
    and its page citation is always exact.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    return splitter.split_documents(pages)
