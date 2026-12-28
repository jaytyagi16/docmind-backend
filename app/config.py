"""Settings. Values in the .env file are loaded as environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

VOYAGE_MODEL = os.getenv("VOYAGE_MODEL", "voyage-4")
EMBEDDING_SIZE = 1024  # numbers per embedding; the database column must match
