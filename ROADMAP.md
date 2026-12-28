# DocMind backend: build it and learn it

DocMind answers questions about PDFs and cites the page each answer came from.

```
PDF -> Documents -> chunks -> embeddings -> pgvector     (once per PDF)
question -> embedding -> closest chunks -> Claude -> answer + page numbers
```

| Step | You build | You learn | Status |
|---|---|---|---|
| 1 | Load a PDF | LangChain `Document`, tables as Markdown | Done |
| 2 | Split it into chunks | LangChain text splitters | Done |
| 3 | Embed the chunks | LangChain `Embeddings`, Voyage | Done |
| 4 | Save them in pgvector | PostgreSQL, vectors, transactions | Done |
| 5 | Search | Vector search in SQL, LangChain vector stores | Done |
| 6 | Answers with page citations | LangChain chat models and messages, Claude citations | Done |
| 7 | API | Background tasks, file uploads, CORS, testing an API | Done |
| 8 | React page, in the `docmind-frontend` repository | Calling the API | Done |
| 9 | Evaluation | Measuring search and answers, tuning chunk size | |

The design is in [docs/LLD.md](docs/LLD.md). Setup is in [README.md](README.md).

## Try each step

Run these from the `docmind-backend` folder.

```bash
.venv/bin/python -m scripts.step1_load
.venv/bin/python -m scripts.step2_chunk 200
.venv/bin/python -m scripts.step3_embed "How many vacation days do I get?"
.venv/bin/python -m scripts.step4_save
.venv/bin/python -m scripts.step5_search "What can I spend on a hotel in Berlin?"
.venv/bin/python -m scripts.step5_langchain "What can I spend on a hotel in Berlin?"
.venv/bin/python -m scripts.step6_ask "What can I spend on a hotel in Berlin?"
```

## Questions to answer in your own words

1. Why does the page number go into the metadata at the very start?
2. What is lost when chunks are too small, and when they are too large?
3. Why must the question and the chunks use the same embedding model?
4. Why are all chunks of a PDF saved in one transaction?
5. Why does finding a close chunk not mean that the answer is in it?
6. Why does the upload answer before the PDF is indexed?
7. Why does the app look up the page number itself instead of asking Claude for it?
