"""Text -> vectors, using a small model that runs on your own machine."""
from fastembed import TextEmbedding
from langchain_core.embeddings import Embeddings

MODEL_NAME = "BAAI/bge-small-en-v1.5"  # 384 numbers per text, reads up to 512 tokens


class LocalEmbeddings(Embeddings):
    """LangChain accepts any embedding model that has these two methods."""

    def __init__(self) -> None:
        self.model = TextEmbedding(MODEL_NAME, cache_dir=".model_cache")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self.model.embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        return next(iter(self.model.query_embed(text))).tolist()
