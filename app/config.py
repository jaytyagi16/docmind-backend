"""Settings. Values in the .env file are loaded as environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

# The default is the local database from docker-compose.yml.
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://docmind:docmind@localhost:5432/docmind")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-6")
VOYAGE_MODEL = os.getenv("VOYAGE_MODEL", "voyage-4")
EMBEDDING_SIZE = 1024  # numbers per embedding; the database column must match
TOP_K = int(os.getenv("TOP_K", "4"))  # chunks to find for each question
