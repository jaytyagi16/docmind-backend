"""Documents -> smaller chunks. Every chunk keeps the metadata of its page."""
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_pages(
    pages: list[Document], chunk_size: int = 500, chunk_overlap: int = 80
) -> list[Document]:

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    return splitter.split_documents(pages)
