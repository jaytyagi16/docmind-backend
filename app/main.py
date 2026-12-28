"""The API. Each endpoint checks the request and calls the code from earlier steps."""
import logging
import tempfile
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated
from uuid import UUID

from anthropic import AnthropicError
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from voyageai.error import VoyageError

from app import qa, store
from app.config import FRONTEND_ORIGIN, MAX_UPLOAD_MB
from app.embeddings import get_embeddings
from app.ingestion import file_hash, index_document
from app.models import AnswerWithSources, DocumentInfo, Question

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once when the server starts."""
    store.create_tables()
    store.fail_unfinished()
    yield


app = FastAPI(title="DocMind", lifespan=lifespan)

# Browsers block a page from calling another address unless that address allows it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


# lru_cache keeps the first result, so all requests share one Voyage and one Claude
# client. Tests replace these two functions with fakes.
@lru_cache
def embedding_model() -> Embeddings:
    return get_embeddings()


@lru_cache
def chat_model() -> BaseChatModel:
    return qa.get_chat_model()


EmbeddingModel = Annotated[Embeddings, Depends(embedding_model)]
ChatModel = Annotated[BaseChatModel, Depends(chat_model)]


def index_upload(document_id: UUID, path: Path, embeddings: Embeddings) -> None:
    """Runs in the background, after the upload request has been answered."""
    try:
        index_document(document_id, path, embeddings)
    except Exception:
        # The user sees the reason in the document's status; the details go to the log.
        logger.exception("Could not index document %s", document_id)
    finally:
        path.unlink()  # only the chunks are needed from here on


@app.post("/documents", status_code=202, response_model=DocumentInfo)
def upload_document(
    file: UploadFile,
    response: Response,
    background_tasks: BackgroundTasks,
    embeddings: EmbeddingModel,
):
    """Upload a PDF. It is indexed in the background, so check its status until it is ready."""
    limit = MAX_UPLOAD_MB * 1024 * 1024
    content = file.file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(413, f"The file is larger than {MAX_UPLOAD_MB} MB.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(415, "The file is not a PDF.")

    filename = Path(file.filename or "document.pdf").name
    document_id, needs_indexing = store.start_document(filename, file_hash(content))
    if needs_indexing:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as saved:
            saved.write(content)
        background_tasks.add_task(index_upload, document_id, Path(saved.name), embeddings)

    document = store.get_document(document_id)
    if document["status"] == "ready":
        response.status_code = 200  # nothing left to do
    return document


@app.get("/documents", response_model=list[DocumentInfo])
def list_documents():
    return store.list_documents()


@app.get("/documents/{document_id}", response_model=DocumentInfo)
def get_document(document_id: UUID):
    document = store.get_document(document_id)
    if document is None:
        raise HTTPException(404, "There is no document with this id.")
    return document


@app.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: UUID) -> None:
    if not store.delete_document(document_id):
        raise HTTPException(404, "There is no document with this id.")


@app.post("/ask", response_model=AnswerWithSources)
def ask(body: Question, embeddings: EmbeddingModel, model: ChatModel):
    """Answer a question from the documents, with the pages the answer came from."""
    try:
        result = qa.answer(body.question, embeddings, model, body.k, body.document_ids)
    except qa.NoDocumentsError:
        raise HTTPException(409, "There are no documents ready to search.")
    except (qa.AnswerError, VoyageError, AnthropicError):
        logger.exception("Could not answer a question")
        raise HTTPException(502, "The AI service gave no answer. Try again in a minute.")
    return AnswerWithSources(answer=result.text, citations=result.citations)
