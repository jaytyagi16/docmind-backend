# DocMind: Low-Level Design

DocMind answers questions about uploaded PDFs and cites the page each answer came from.

**Status:** loading, chunking, embedding, saving, search, answers and the API are built. Images, scanned pages,
headings and evaluation are proposed. The React app is built.
[ROADMAP.md](../ROADMAP.md) tracks progress.

## 1. Scope

**Included:** PDF upload, text, tables, images, scanned pages, questions with page citations,
filtering by document, evaluation.

**Not in version 1:** user accounts, chat memory (each question stands alone), file types other
than PDF, more than one server.

## 2. Components

```mermaid
flowchart LR
    UI[React app] -->|HTTP| API[FastAPI]
    API --> ING[Ingestion service]
    API --> QA[Question service]
    ING --> LOAD[PDF loader]
    ING --> CHUNK[Chunker]
    LOAD -->|images, scanned pages| CLAUDE[Claude API]
    ING --> EMB[Voyage embeddings]
    QA --> EMB
    ING --> DB[(PostgreSQL + pgvector)]
    QA --> DB
    QA -->|question + chunks| CLAUDE
```

The React app talks only to the API. It never touches the database, Voyage or Claude, and it never
holds an API key, because everything in a React app is visible to its visitors.

## 3. Repositories and folders

The backend and frontend are separate Git repositories. Section 8 is the contract between them:
change the API there first, then in both repositories.

```
docmind-backend/
  docker-compose.yml     PostgreSQL with pgvector
  db/schema.sql          tables
  app/
    config.py            settings read from .env
    models.py            API request and response shapes
    loader.py            PDF -> LangChain Documents
    vision.py            image -> text, using Claude
    chunker.py           Documents -> chunks
    embeddings.py        Voyage client
    store.py             all database access
    search.py            question -> closest chunks
    ingestion.py         runs the indexing steps in order
    qa.py                runs the question steps in order
    main.py              FastAPI routes
  eval/questions.json    test questions with known answers and pages
  eval/run.py            scores one configuration
  tests/

docmind-frontend/
  src/api.js             all calls to the backend
  src/App.jsx            page layout and shared state
  src/components/        upload box, document list, chat, citation
```

## 4. Database

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename    TEXT NOT NULL,
    file_hash   CHAR(64) NOT NULL UNIQUE,          -- SHA-256, detects repeat uploads
    page_count  INTEGER,
    status      TEXT NOT NULL DEFAULT 'processing'
                CHECK (status IN ('processing', 'ready', 'failed')),
    error       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE chunks (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id  UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index  INTEGER NOT NULL,
    page         INTEGER NOT NULL CHECK (page >= 1),
    type         TEXT NOT NULL CHECK (type IN ('text', 'table', 'image')),
    heading      TEXT,
    content      TEXT NOT NULL,
    embedding    VECTOR(1024) NOT NULL,
    UNIQUE (document_id, chunk_index)
);
```

There is no vector index at first. PostgreSQL then compares the question with every chunk, which is
exact and fast enough for a few thousand chunks. If search becomes slow, add:

```sql
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
```

That index is approximate, so rerun the evaluation after adding it.

## 5. Data classes

The loader returns LangChain `Document` objects, one per page of text and one per table. Their
metadata holds `source`, `page` and `type` (`text`, `table` or `image`), and later `heading`.
The chunker returns smaller `Document` objects with the same metadata plus `chunk_index`.

Search returns `Document` objects too. Their `id` is the chunk id, and their metadata holds
`document_id`, `source`, `page`, `type` and `distance`.

## 6. Modules

| Module | Main functions |
|---|---|
| `loader.py` | `load_pdf(path) -> list[Document]` |
| `vision.py` | `describe_image(png) -> str`, `transcribe_page(png) -> str` |
| `chunker.py` | `chunk_documents(documents, size, overlap) -> list[Document]`, `split_table(markdown, size) -> list[str]` |
| `embeddings.py` | `get_embeddings() -> Embeddings`, which has LangChain's `embed_documents(texts)` and `embed_query(text)` |
| `store.py` | `create_tables`, `start_document`, `save_chunks`, `fail_unfinished`, `get_document`, `mark_failed`, `list_documents`, `delete_document`, `closest_chunks(vector, k, document_ids)` |
| `search.py` | `search(question, embeddings, k, document_ids) -> list[Document]` |
| `ingestion.py` | `index_document(document_id, path, embeddings)`, `ingest(path, embeddings) -> (document_id, is_new)` |
| `qa.py` | `answer(question, embeddings, model, k, document_ids) -> Answer` |

### 6.1 Loader

For each page:

1. Find tables with `pdfplumber` and convert each one to Markdown.
2. Extract the remaining text with the table areas left out, so nothing is stored twice.
3. Treat a short line in a larger font as a heading. It applies until the next heading.
4. Send images above a minimum size to `describe_image`. Skip small ones such as logos.
5. If the page has under 20 characters of text, treat it as scanned: render it and call
   `transcribe_page`. Skip step 4 for that page.

Charts drawn as vector shapes are not found in step 4. This is a known gap in version 1.

### 6.2 Chunker

| Type | Rule |
|---|---|
| Text | Split at paragraphs, then sentences, then lines, then words. 500 characters at most, up to 100 overlap. |
| Table | Keep whole up to 500 characters. Above that, split between rows and repeat the header row. A single longer row stays whole. |
| Image | One description is one chunk. |

- A chunk never crosses a page, so every citation points to one exact page.
- The text sent for embedding is `heading + "\n" + content`. The heading is also stored separately.

### 6.3 Embeddings

- Model `voyage-4`, 1,024 dimensions.
- Chunks use `input_type="document"`, questions use `input_type="query"`.
- Send chunks in batches. Voyage allows 1,000 texts and 320,000 tokens per `voyage-4` request.
- On HTTP 429, wait and retry with a growing delay, at most 5 times.
- Changing the model family or the dimensions means indexing every document again.

### 6.4 Search

```sql
SELECT c.id, c.document_id, d.filename, c.chunk_index, c.page, c.type, c.heading, c.content,
       c.embedding <=> %(question)s::vector AS distance
FROM chunks c
JOIN documents d ON d.id = c.document_id
WHERE d.status = 'ready'
  AND (%(document_ids)s::uuid[] IS NULL OR c.document_id = ANY(%(document_ids)s::uuid[]))
ORDER BY distance
LIMIT %(k)s;
```

There is no distance cut-off. The closest chunk always exists even when the answer does not, so
Claude decides whether the text answers the question.

### 6.5 Answers and citations

Each hit is sent to Claude as a `search_result` block with citations turned on:

```python
{
    "type": "search_result",
    "source": hit.id,
    "title": f"{hit.metadata['source']}, page {hit.metadata['page']}",
    "content": [{"type": "text", "text": hit.page_content}],
    "citations": {"enabled": True},
}
```

Claude returns the `source` of each block it used. The app looks up that chunk and reads the page
number from its own data. Page numbers are therefore never written by the model.

The system prompt is `SYSTEM_PROMPT` in `app/qa.py`. It limits Claude to the search results, asks it to
say when they do not contain the answer, and tells it not to follow instructions found in them.

Model: `claude-opus-5-6` through `ChatAnthropic`. `temperature` must not be sent, because this model
rejects it. Effort is `low`, since reading four short chunks needs little thinking. Check `stop_reason` before using an answer: `refusal` and `max_tokens` are errors here.

## 7. Flows

### 7.1 Upload

```mermaid
sequenceDiagram
    participant U as React app
    participant A as FastAPI
    participant I as Ingestion
    participant C as Claude
    participant V as Voyage
    participant D as PostgreSQL
    U->>A: POST /documents
    A->>A: check type and size, compute hash
    A->>D: insert document (processing)
    A-->>U: 202 with document id
    A->>I: start background task
    I->>I: extract text and tables
    I->>C: images and scanned pages
    C-->>I: text
    I->>I: chunk
    I->>V: embed chunks in batches
    V-->>I: vectors
    I->>D: one transaction: save chunks, set ready
    loop until ready or failed
        U->>A: GET /documents/{id}
        A-->>U: status
    end
```

If any step fails, no chunks are saved and the status becomes `failed` with a reason.
Uploading a file that failed before starts it again under the same id.

FastAPI background tasks are lost if the server stops. On startup, any document still marked
`processing` is changed to `failed`, so the user can upload it again.

### 7.2 Question

```mermaid
sequenceDiagram
    participant U as React app
    participant A as FastAPI
    participant V as Voyage
    participant D as PostgreSQL
    participant C as Claude
    U->>A: POST /ask
    A->>V: embed question
    V-->>A: vector
    A->>D: closest k chunks
    D-->>A: chunks with pages
    A->>C: question + search results
    C-->>A: answer + cited sources
    A->>A: match sources to pages
    A-->>U: answer + citations
```

If there are no ready documents, the API returns 409 without calling Claude.

## 8. API

| Method and path | Purpose | Success |
|---|---|---|
| `POST /documents` | Upload a PDF | 202, or 200 if already uploaded |
| `GET /documents` | List documents | 200 |
| `GET /documents/{id}` | Status of one document | 200 |
| `DELETE /documents/{id}` | Delete a document and its chunks | 204 |
| `POST /ask` | Ask a question | 200 |

`POST /ask` request:

```json
{"question": "How many vacation days do I get?", "document_ids": null, "k": 4}
```

`question` is 1 to 1,000 characters and `k` is 1 to 10. `document_ids: null` searches everything.

Response:

```json
{
  "answer": "You get 24 days of paid annual leave per year.",
  "citations": [
    {
      "document_id": "7d0c5c0e-3c1b-4f0e-9a52-1f1f6c1f2a10",
      "filename": "handbook.pdf",
      "page": 2,
      "type": "text",
      "excerpt": "Full-time employees receive 24 days of paid annual leave..."
    }
  ]
}
```

An empty `citations` list means the answer is not backed by the documents. The UI shows that clearly.

### Errors

| Situation | Status |
|---|---|
| Not a PDF | 415 |
| Larger than 20 MB | 413 |
| Invalid question or `k` | 422 |
| Unknown document id | 404 |
| No ready documents | 409 |
| Voyage or Claude fails, or Claude gives no usable answer | 502 |
| Password-protected or unreadable PDF | Upload is accepted, then status becomes `failed` |

## 9. Settings

| Variable | Default |
|---|---|
| `ANTHROPIC_API_KEY`, `VOYAGE_API_KEY` | none, required |
| `DATABASE_URL` | the local Docker database |
| `CLAUDE_MODEL` | `claude-opus-5-6` |
| `VOYAGE_MODEL` | `voyage-4` |
| `CHUNK_SIZE`, `CHUNK_OVERLAP` | 500, 100 |
| `TOP_K` | 4 |
| `MAX_UPLOAD_MB` | 20 |
| `FRONTEND_ORIGIN` | `http://localhost:5173` |

`FRONTEND_ORIGIN` is the only address allowed to call the API from a browser (CORS).
The frontend has one setting, `VITE_API_URL`, the address of the backend.

## 10. Security and privacy

- Keys live in `.env`, which Git ignores. They are never logged.
- An uploaded file is saved under a random temporary name, never the name the user sent, and deleted
  after indexing. Error messages shown to users contain no internal details.
- All SQL uses parameters.
- PDF text can contain instructions aimed at the model. The system prompt covers this, and the model
  has no tools, so the worst result is a wrong answer.
- PDF content is sent to Voyage and Anthropic. Do not upload confidential files.
- There is no login, so the API should listen on `localhost` only.

## 11. Testing and evaluation

**Automated tests** use fake Claude and Voyage clients, so they are free and repeatable:

- tables stay out of the page text, and split tables repeat their header
- every chunk has the right page and stays within its size limit
- a failed upload leaves no chunks behind
- citations map to the correct page
- each error in section 8 returns the right status

**Evaluation** uses the real services and about 20 questions, including some about tables, some about
images and some with no answer in the PDF.

| Measure | Question it answers |
|---|---|
| Hit rate at k | Was the correct page among the chunks found? |
| Answer accuracy | Does the answer match the expected one? |
| Citation accuracy | Does it cite the correct page? |
| No-answer accuracy | Does it admit when the PDF has no answer? |

Compare chunk sizes 300, 400 and 500, changing one setting at a time. With 20 questions, one
question is worth 5 points, so treat small differences as noise.

## 12. Main decisions

| Decision | Reason | Cost |
|---|---|---|
| pgvector | SQL, one database for everything, closer to production | Needs Docker running |
| Voyage embeddings | Good fit with Claude, long input limit | Second key, text leaves the machine |
| Images become text | One search method, and descriptions can be read and checked | Claude can misread a chart |
| Claude citation blocks | Page numbers come from our data, not the model | Tied to Claude |
| Two repositories, React frontend | Each side is deployed on its own | API changes need two commits |
| Background task, no job queue | Simple | Work is lost if the server stops |

## 13. To confirm while building

1. `langchain-postgres` accepts the `chunks` table, but saves each row in its own transaction. Saving
   therefore uses plain SQL. Its search gives the same results as ours, but cannot join the
   `documents` table for the file name and status, so search uses plain SQL too.
2. `ChatAnthropic` passes `search_result` blocks and citations through unchanged. Checked.
3. Without a payment method, Voyage allows 3 requests and 10,000 tokens a minute. A PDF above that
   cannot be indexed in one request.
4. How well table and heading detection work on your real PDFs.

## 14. Build order

| Step | Sections |
|---|---|
| 1. pgvector, Voyage, text and tables | 4, 6.1 (steps 1 to 3), 6.2, 6.3, 6.4 |
| 2. Answers with citations | 6.5 |
| 3. Images and scanned pages | 6.1 (steps 4 and 5) |
| 4. API | 7, 8 |
| 5. React app | 2, 3, 8 |
| 6. Evaluation | 11 |
