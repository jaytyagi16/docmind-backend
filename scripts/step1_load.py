"""Step 1: look at the Documents made from a PDF.

Usage: .venv/bin/python -m scripts.step1_load [path to a PDF]
"""
import sys

from app.loader import load_pdf

path = sys.argv[1] if len(sys.argv) > 1 else "data/handbook.pdf"
documents = load_pdf(path)

print(f"{len(documents)} Documents")
for document in documents:
    print("\n" + "-" * 60)
    print("metadata:    ", document.metadata)
    print("page_content:")
    print(document.page_content)
