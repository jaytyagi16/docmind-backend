"""Documents -> smaller Documents ("chunks") that can be searched precisely."""
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 500  # most characters in a chunk, for text and tables
CHUNK_OVERLAP = 100

# Where to cut, best place first. PDF text has a line break at the end of every
# printed line, so the end of a sentence is a better place than a line break.
SEPARATORS = ["\n\n", ".\n", ". ", "\n", " ", ""]


def split_table(markdown: str, max_size: int = CHUNK_SIZE) -> list[str]:
    """Split a Markdown table between rows, repeating the header in each part.

    A single row that is longer than max_size is kept whole.
    """
    if len(markdown) <= max_size:
        return [markdown]

    names, dashes, *rows = markdown.split("\n")
    header = f"{names}\n{dashes}"

    parts = []
    current = header
    for row in rows:
        is_full = len(current) + 1 + len(row) > max_size
        if is_full and current != header:
            parts.append(current)
            current = header
        current += "\n" + row
    parts.append(current)
    return parts


def chunk_documents(
    documents: list[Document],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> list[Document]:
    """Split the Documents of one PDF. Each chunk keeps its metadata and gets a number.

    Documents are split one at a time, so a chunk never crosses a page.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=SEPARATORS,
        keep_separator="end",  # leave the full stop on the sentence it ends
    )

    chunks = []
    for document in documents:
        if document.metadata["type"] == "table":
            texts = split_table(document.page_content, chunk_size)
        else:
            texts = splitter.split_text(document.page_content)

        for text in texts:
            metadata = {**document.metadata, "chunk_index": len(chunks)}
            chunks.append(Document(page_content=text, metadata=metadata))
    return chunks
