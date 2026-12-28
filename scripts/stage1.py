"""Stage 1 playground. Usage: python -m scripts.stage1 "your question" [chunk_size]"""
import sys

from app.chunker import chunk_documents
from app.embeddings import LocalEmbeddings
from app.loader import load_pdf
from app.store import index_chunks, open_store, search

question = sys.argv[1] if len(sys.argv) > 1 else "How many vacation days do I get?"
chunk_size = int(sys.argv[2]) if len(sys.argv) > 2 else 500

pages = load_pdf("data/handbook.pdf")
chunks = chunk_documents(pages, chunk_size=chunk_size, chunk_overlap=chunk_size // 6)
print(f"{len(pages)} pages -> {len(chunks)} chunks of up to {chunk_size} characters")

embeddings = LocalEmbeddings()
vector = embeddings.embed_query(question)
print(f"Question -> {len(vector)} numbers, starting {[round(n, 3) for n in vector[:4]]}")

store = open_store(embeddings)
index_chunks(store, chunks)

print(f"\nClosest chunks to: {question!r}")
for doc, distance in search(store, question, k=3):
    print(f"\n[page {doc.metadata['page']}] distance {distance:.3f}\n{doc.page_content}")
