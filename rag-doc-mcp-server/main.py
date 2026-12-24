# main.py
import logging
import sys

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

import ingestion
import retrieval
import vectorstore

# stderr only: stdout is reserved for the MCP protocol
logging.basicConfig(stream=sys.stderr, level=logging.INFO)
log = logging.getLogger("rag-doc-mcp")

mcp = FastMCP("rag-doc-mcp")


@mcp.tool
def upload_document(source: str) -> str:
    """Upload a document so it can be searched later.

    Args:
        source: Either the full local path of a PDF, TXT or DOCX file on the user's
            computer (for example C:\\Users\\me\\Documents\\guide.pdf) or an http(s)
            URL of a documentation web page. Files attached in the chat are NOT
            accessible; the user must give a file path or URL.

    The text is extracted, split into chunks, converted to embeddings and stored
    in Pinecone. Returns a success message.
    """
    try:
        chunks, ids = ingestion.prepare_document(source)
        stored = vectorstore.add_chunks(chunks, ids)
    except ValueError as e:
        raise ToolError(f"Upload failed: {e}")
    except Exception as e:
        log.exception("Unexpected error during upload")
        raise ToolError(f"Upload failed unexpectedly ({type(e).__name__}): {e}")

    name = chunks[0].metadata.get("source", source)
    return (
        f"Success: '{name}' was processed and {stored} chunks were stored in Pinecone. "
        "It can now be searched with search_document (allow a few seconds for indexing)."
    )


@mcp.tool
def search_document(query: str) -> str:
    """Search the uploaded documents for passages relevant to a question.

    Args:
        query: A natural-language question or search phrase.

    Returns the most relevant text passages with their source (file name or URL)
    and page number when available. Use ONLY these passages to answer the user's
    question, mention the source, and say so if the passages don't contain the answer.
    """
    try:
        passages = retrieval.search(query)
    except ValueError as e:
        raise ToolError(f"Search failed: {e}")
    except Exception as e:
        log.exception("Unexpected error during search")
        raise ToolError(f"Search failed unexpectedly ({type(e).__name__}): {e}")

    return retrieval.format_results(passages)


if __name__ == "__main__":
    mcp.run()  # starts the server over stdio, which is what Claude Desktop expects