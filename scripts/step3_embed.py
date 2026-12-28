"""Step 3: embed the chunks and a question, then compare them.

Usage: .venv/bin/python -m scripts.step3_embed ["your question"]
Sends the sample PDF's text to Voyage and uses a few hundred tokens.
"""
import math
import sys

from app.chunker import chunk_documents
from app.embeddings import get_embeddings
from app.loader import load_pdf


def similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity: closer to 1 means closer in meaning."""
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.hypot(*a) * math.hypot(*b))


question = sys.argv[1] if len(sys.argv) > 1 else "How many vacation days do I get?"

chunks = chunk_documents(load_pdf("data/handbook.pdf"))
embeddings = get_embeddings()

chunk_vectors = embeddings.embed_documents([c.page_content for c in chunks])
question_vector = embeddings.embed_query(question)

print(f"{len(chunks)} chunks -> {len(chunk_vectors)} embeddings of {len(chunk_vectors[0])} numbers")
print("Chunk 0 starts with:", [round(n, 3) for n in chunk_vectors[0][:5]])

print(f"\nQuestion: {question}\n\nsimilarity  page  chunk")
scored = [(similarity(question_vector, v), c) for v, c in zip(chunk_vectors, chunks)]
for score, chunk in sorted(scored, key=lambda pair: pair[0], reverse=True):
    start = chunk.page_content[:60].replace("\n", " ")
    print(f"{score:10.3f}  {chunk.metadata['page']:>4}  {start}...")
