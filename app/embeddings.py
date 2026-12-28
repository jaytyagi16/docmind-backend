"""Text -> embeddings (lists of numbers that represent meaning)."""
from fastembed import TextEmbedding
from langchain_core.embeddings import Embeddings
from langchain_voyageai import VoyageAIEmbeddings
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential
from voyageai.error import APIConnectionError, RateLimitError, ServiceUnavailableError, Timeout

from app.config import EMBEDDING_SIZE, VOYAGE_MODEL

# Try up to 6 times, waiting 2, 4, 8, 16 and 30 seconds. Only for problems that
# can go away by themselves: a wrong API key fails immediately.
retry_when_busy = retry(
    retry=retry_if_exception_type(
        (RateLimitError, ServiceUnavailableError, Timeout, APIConnectionError)
    ),
    wait=wait_exponential(multiplier=2, max=30),
    stop=stop_after_attempt(6),
    reraise=True,
)


class VoyageEmbeddings(VoyageAIEmbeddings):
    """LangChain's Voyage embeddings, plus retries."""

    @retry_when_busy
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return super().embed_documents(texts)

    @retry_when_busy
    def embed_query(self, text: str) -> list[float]:
        return super().embed_query(text)


def get_embeddings() -> Embeddings:
    """The embedding model DocMind uses. Reads VOYAGE_API_KEY from .env."""
    return VoyageEmbeddings(model=VOYAGE_MODEL, output_dimension=EMBEDDING_SIZE)


class LocalEmbeddings(Embeddings):
    """Old local model. Only stage 1 uses it; step 4 (pgvector) removes it."""

    def __init__(self) -> None:
        self.model = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir=".model_cache")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self.model.embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        return next(iter(self.model.query_embed(text))).tolist()
