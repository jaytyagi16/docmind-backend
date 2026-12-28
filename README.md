# DocMind backend

FastAPI service that answers questions about PDFs and cites the page each answer came from.
The React interface lives in a separate repository, `docmind-frontend`.

**Status:** PDF search works (stage 1). Answers, the API and pgvector are not built yet.

- [Design](docs/LLD.md)
- [Learning roadmap](ROADMAP.md)

## Setup

Requires Python 3.12.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m scripts.stage1 "How many vacation days do I get?"
.venv/bin/python -m pytest
```
