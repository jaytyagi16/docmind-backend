"""Step 4: index a PDF in PostgreSQL, then show the saved rows with plain SQL.

Usage: .venv/bin/python -m scripts.step4_save [path to a PDF]
"""
import sys

from app import store
from app.embeddings import get_embeddings
from app.ingestion import ingest

path = sys.argv[1] if len(sys.argv) > 1 else "data/handbook.pdf"

store.create_tables()
document_id, is_new = ingest(path, get_embeddings())
print("Indexed now." if is_new else "Already in the database, so Voyage was not called.")

with store.connect() as db:
    document = db.execute("SELECT * FROM documents WHERE id = %s", [document_id]).fetchone()
    chunks = db.execute(
        """
        SELECT chunk_index, page, type, left(content, 45) AS content,
               vector_dims(embedding) AS numbers
        FROM chunks WHERE document_id = %s ORDER BY chunk_index
        """,
        [document_id],
    ).fetchall()

print("\ndocuments table:")
for column, value in document.items():
    print(f"  {column:<11} {value}")

print("\nchunks table:\nindex  page  type   numbers  content")
for row in chunks:
    text = row["content"].replace("\n", " ")
    print(f"{row['chunk_index']:>5}  {row['page']:>4}  {row['type']:<5}  {row['numbers']:>7}  {text}...")
