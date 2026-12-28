# DocMind: build it and learn it

DocMind answers questions about a PDF and cites the page each answer came from.

```
PDF -> pages -> chunks -> vectors -> ChromaDB          (indexing, once per PDF)
question -> vector -> closest chunks -> Claude -> answer + page numbers
```

| Stage | You build | You learn | Status |
|---|---|---|---|
| 1 | PDF to searchable chunks | LangChain documents and splitters, embeddings, ChromaDB | Code ready, exercises below |
| 2 | Answers with page citations | LangChain chat models and prompts, Claude API | |
| 3 | `POST /documents`, `POST /ask` | FastAPI around a RAG pipeline | |
| 4 | Upload and chat page, in the `docmind-frontend` repository | React components, state, calling an API | |
| 5 | Test questions and a score for each setting | Retrieval and answer evaluation, tuning chunk size and prompts | |

## Setup

Run every command from the `docmind-backend` folder. They call `.venv/bin/python` directly, so they
work even if your shell has an alias for `python`.

On another machine, first follow the setup in `README.md`.

## Stage 1: search a PDF by meaning

Read the files in this order. Each one is short.

1. `app/loader.py`: a LangChain `Document` is text plus a metadata dictionary.
   The page number goes into the metadata here, and that is what makes citations possible later.
2. `app/chunker.py`: splits Documents into smaller ones. Text is cut at the end of a sentence,
   and a split table repeats its header.
3. `app/embeddings.py`: turns text into 384 numbers. Texts with similar meaning get similar numbers.
4. `app/store.py`: ChromaDB keeps the text, metadata and vectors on disk and finds the closest vectors.

Run it:

```bash
.venv/bin/python -m scripts.stage1 "How many vacation days do I get?"
```

The handbook never says "vacation"; it says "annual leave". The search still finds page 2.

### Exercises

1. **Chunk size.** Compare `.venv/bin/python -m scripts.step2_chunk 200` with sizes 60 and 800.
   At which size does a chunk stop making sense when you read it alone? At which size does one
   chunk cover several topics?
2. **A question with no answer.** Ask "What is the CEO's name?". You still get three results.
   Compare their distances with a question that has an answer. Could you pick a safe cut-off?
3. **Write code: filter by file.** Add an optional `source` argument to `search()` in `app/store.py`
   so it searches one PDF only. Hint: `similarity_search_with_score` accepts
   `filter={"source": "handbook.pdf"}`. Add a test for it.
4. **Your own PDF.** Put one in `data/`, change the path in `scripts/stage1.py`, and read the chunks.
   Look for tables and headers that came out badly.

Check your work with `.venv/bin/python -m pytest`.

### You are ready for stage 2 when you can explain

- why pages are split one at a time instead of joining the whole PDF first
- what is lost when chunks are too small, and when they are too large
- why the question and the chunks must use the same embedding model
- why finding a close chunk does not mean the answer is in it
