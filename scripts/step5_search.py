"""Step 5: find the chunks closest to a question.

Usage: .venv/bin/python -m scripts.step5_search "your question" [how many]
Run scripts.step4_save first, so there is something to search.
"""
import sys

from app.config import TOP_K
from app.embeddings import get_embeddings
from app.search import search

question = sys.argv[1] if len(sys.argv) > 1 else "How many vacation days do I get?"
k = int(sys.argv[2]) if len(sys.argv) > 2 else TOP_K

print("Question:", question)
for place, chunk in enumerate(search(question, get_embeddings(), k), start=1):
    info = chunk.metadata
    print(f"\n{place}. {info['source']}, page {info['page']} ({info['type']}), "
          f"distance {info['distance']:.3f}")
    print(chunk.page_content)
