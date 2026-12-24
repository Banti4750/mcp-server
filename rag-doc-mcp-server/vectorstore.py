# vectorstore.py
import sys
import time

from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec

import config

_store = None  # created once, then reused


def _log(message: str) -> None:
    # IMPORTANT: MCP over stdio uses stdout for protocol messages.
    # Never print() normally in this project, always write to stderr.
    print(message, file=sys.stderr)


def _get_index():
    """Connect to the Pinecone index, creating it on first use."""
    pc = Pinecone(api_key=config.PINECONE_API_KEY)
    name = config.PINECONE_INDEX_NAME

    if name not in pc.list_indexes().names():
        _log(f"Creating Pinecone index '{name}' ...")
        pc.create_index(
            name=name,
            dimension=config.EMBEDDING_DIMENSION,
            metric="cosine",
            spec=ServerlessSpec(cloud=config.PINECONE_CLOUD, region=config.PINECONE_REGION),
        )
        while not pc.describe_index(name).status["ready"]:
            time.sleep(1)

    description = pc.describe_index(name)
    if description.dimension != config.EMBEDDING_DIMENSION:
        raise ValueError(
            f"Pinecone index '{name}' has dimension {description.dimension}, but "
            f"{config.EMBEDDING_MODEL} needs {config.EMBEDDING_DIMENSION}. "
            "Delete the index in the Pinecone console or use a different PINECONE_INDEX_NAME."
        )
    return pc.Index(name)


def get_vector_store() -> PineconeVectorStore:
    global _store
    if _store is None:
        config.validate_config()
        embeddings = HuggingFaceEmbeddings(
            model_name=config.EMBEDDING_MODEL,
        )
        _store = PineconeVectorStore(
            index=_get_index(),
            embedding=embeddings,
            namespace=config.NAMESPACE,
        )
    return _store


def add_chunks(chunks: list[Document], ids: list[str]) -> int:
    """Embed the chunks and store them in Pinecone. Returns how many were stored."""
    get_vector_store().add_documents(documents=chunks, ids=ids)
    return len(chunks)


# Quick self-test:  uv run python vectorstore.py
if __name__ == "__main__":
    index = _get_index()
    print("Connected to Pinecone. Index stats:")
    print(index.describe_index_stats())