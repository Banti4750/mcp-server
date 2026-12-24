# retrieval.py
import sys

import config
import vectorstore


def search(query: str, top_k: int = config.TOP_K) -> list[dict]:
    """Return the most relevant chunks for a natural-language query."""
    query = query.strip()
    if not query:
        raise ValueError("Please provide a question or search phrase.")

    store = vectorstore.get_vector_store()
    results = store.similarity_search_with_score(query, k=top_k)

    passages = []
    for doc, score in results:
        passages.append(
            {
                "text": doc.page_content,
                "source": doc.metadata.get("source", "unknown"),
                "page": doc.metadata.get("page"),  # only PDFs have pages
                "chunk_index": doc.metadata.get("chunk_index"),
                "score": round(float(score), 3),  # cosine similarity: higher = more relevant
            }
        )
    return passages


def format_results(passages: list[dict]) -> str:
    """Turn results into plain text that Claude can read and cite."""
    if not passages:
        return (
            "No relevant passages found. A document may not have been uploaded yet; "
            "try upload_document first."
        )

    blocks = []
    for number, p in enumerate(passages, start=1):
        location = f"Source: {p['source']}"
        if p["page"] is not None:
            location += f", page {p['page']}"
        blocks.append(f"[{number}] {location} (relevance {p['score']})\n{p['text']}")
    return "\n\n---\n\n".join(blocks)


# Quick self-test:  uv run python retrieval.py "your question"
if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What is this document about?"
    try:
        print(format_results(search(question)))
    except ValueError as e:
        sys.exit(f"Error: {e}")