"""Step 5, for comparison: the same search with LangChain's vector store.

Usage: .venv/bin/python -m scripts.step5_langchain "your question"
The app itself uses the SQL in app/store.py.
"""
import sys

from langchain_postgres import PGEngine, PGVectorStore

from app.config import DATABASE_URL, TOP_K
from app.embeddings import get_embeddings

question = sys.argv[1] if len(sys.argv) > 1 else "How many vacation days do I get?"

engine = PGEngine.from_connection_string(
    DATABASE_URL.replace("postgresql://", "postgresql+psycopg://")
)
vector_store = PGVectorStore.create_sync(
    engine,
    embedding_service=get_embeddings(),
    table_name="chunks",
    id_column="id",
    metadata_columns=["document_id", "page", "type"],
)

# LangChain embeds the question, writes the SQL and builds the Documents.
print("Question:", question)
for chunk, distance in vector_store.similarity_search_with_score(question, k=TOP_K):
    start = chunk.page_content[:60].replace("\n", " ")
    print(f"page {chunk.metadata['page']}, distance {distance:.3f}  {start}...")
