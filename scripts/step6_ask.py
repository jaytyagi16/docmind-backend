"""Step 6: ask a question and get an answer with its pages.

Usage: .venv/bin/python -m scripts.step6_ask "your question"
Uses Voyage and Claude. A question costs about 1 cent.
"""
import sys

from app.embeddings import get_embeddings
from app.qa import answer, get_chat_model

question = sys.argv[1] if len(sys.argv) > 1 else "How many vacation days do I get?"
result = answer(question, get_embeddings(), get_chat_model())

print("Question:", question)
print("\nAnswer:", result.text)
if not result.citations:
    print("\nNo source found for this answer.")
for citation in result.citations:
    print(f"\nSource: {citation.filename}, page {citation.page} ({citation.type})")
    print(citation.excerpt)
