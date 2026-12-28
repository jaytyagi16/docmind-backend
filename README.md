# DocMind backend

FastAPI service that answers questions about PDFs and cites the page each answer came from.
The React interface lives in a separate repository, `docmind-frontend`.

**Status:** the API works. Images, scanned pages and section headings are not supported yet.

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

Start the API:

```bash
.venv/bin/python -m uvicorn app.main:app --reload --reload-dir app
```

Open http://localhost:8000/docs to try every endpoint in the browser.

Run the tests, which use a separate database and make no paid calls:

```bash
.venv/bin/python -m pytest
```

`docker compose stop` stops the database and keeps its data.
