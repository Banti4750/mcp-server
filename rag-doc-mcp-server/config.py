# config.py
import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project folder, no matter where the program is launched from.
# (Claude Desktop may start the server from a different working directory.)
load_dotenv(Path(__file__).parent / ".env")

# --- Secrets / environment settings ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "rag-doc-mcp")
PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")

# --- Fixed settings ---
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSION = 1536  # output size of text-embedding-3-small
CHUNK_SIZE = 1000           # characters per chunk
CHUNK_OVERLAP = 200         # characters shared between neighbouring chunks
TOP_K = 4                   # how many chunks a search returns
NAMESPACE = "documents"     # a folder-like partition inside the Pinecone index


def validate_config() -> None:
    """Raise a clear error if a required key is missing."""
    required = {
        "OPENAI_API_KEY": OPENAI_API_KEY,
        "PINECONE_API_KEY": PINECONE_API_KEY,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise ValueError(
            f"Missing settings in .env: {', '.join(missing)}. "
            "Open the .env file in the project folder and fill them in."
        )