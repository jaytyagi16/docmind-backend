# DocMind backend

FastAPI service that answers questions about PDFs and cites the page each answer came from.
The React interface lives in a separate repository, `docmind-frontend`.

**Status:** PDFs can be indexed, and questions get answers with page citations. The API is not built yet.

- [Design](docs/LLD.md)
- [Learning roadmap](ROADMAP.md)

## Setup

Requires Python 3.12 and Docker.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp -n .env.example .env
docker compose up -d --wait
```

Add your Voyage and Claude API keys to `.env`, then index the sample PDF and ask a question:

```bash
.venv/bin/python -m scripts.step4_save
.venv/bin/python -m scripts.step6_ask "How many vacation days do I get?"
```

Run the tests, which use a separate database and make no paid calls:

```bash
.venv/bin/python -m pytest
```

`docker compose stop` stops the database and keeps its data.
