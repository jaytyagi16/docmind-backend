"""Step 2: look at the chunks made from a PDF.

Usage: .venv/bin/python -m scripts.step2_chunk [chunk_size] [overlap] [path to a PDF]
"""
import sys

from app.chunker import CHUNK_OVERLAP, CHUNK_SIZE, chunk_documents
from app.loader import load_pdf

size = int(sys.argv[1]) if len(sys.argv) > 1 else CHUNK_SIZE
overlap = int(sys.argv[2]) if len(sys.argv) > 2 else min(CHUNK_OVERLAP, size // 5)
path = sys.argv[3] if len(sys.argv) > 3 else "data/handbook.pdf"

documents = load_pdf(path)
chunks = chunk_documents(documents, size, overlap)

print(f"{len(documents)} Documents -> {len(chunks)} chunks (size {size}, overlap {overlap})")
for chunk in chunks:
    info = chunk.metadata
    print(f"\n--- chunk {info['chunk_index']} | page {info['page']} | {info['type']} "
          f"| {len(chunk.page_content)} characters")
    print(chunk.page_content)
