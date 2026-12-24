# ingestion.py
import hashlib
import re
import sys
from pathlib import Path

import docx2txt
import httpx
from bs4 import BeautifulSoup
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

import config


# ---------- Extractors: each returns a list of Documents (text + metadata) ----------

def extract_pdf(path: Path) -> list[Document]:
    reader = PdfReader(str(path))
    if reader.is_encrypted and not reader.decrypt(""):
        raise ValueError("This PDF is password-protected. Remove the password and try again.")
    docs = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            docs.append(Document(page_content=text, metadata={"page": page_number}))
    return docs


def extract_txt(path: Path) -> list[Document]:
    # utf-8-sig silently removes the BOM that Windows editors sometimes add
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    return [Document(page_content=text, metadata={})]


def extract_docx(path: Path) -> list[Document]:
    text = docx2txt.process(str(path))
    return [Document(page_content=text, metadata={})]


def extract_url(url: str) -> list[Document]:
    response = httpx.get(
        url,
        follow_redirects=True,
        timeout=30,
        headers={"User-Agent": "rag-doc-mcp/0.1"},
    )
    response.raise_for_status()

    content_type = response.headers.get("content-type", "").lower()
    if "html" not in content_type and "text" not in content_type:
        raise ValueError(
            f"The URL returned '{content_type or 'unknown'}' content, not a web page. "
            "For PDFs/DOCX, download the file and pass its local path instead."
        )

    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()  # remove page furniture that isn't real content

    text = soup.get_text(separator="\n")
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    return [Document(page_content=text, metadata={})]


EXTRACTORS = {".pdf": extract_pdf, ".txt": extract_txt, ".docx": extract_docx}


# ---------- Main entry point ----------

def is_url(source: str) -> bool:
    return source.lower().startswith(("http://", "https://"))


def prepare_document(source: str) -> tuple[list[Document], list[str]]:
    """Turn a file path or URL into (chunks, chunk_ids). Raises ValueError with a friendly message."""
    source = source.strip().strip('"').strip("'")  # users often paste paths with quotes
    if not source:
        raise ValueError("Please provide a file path or a URL.")

    try:
        if is_url(source):
            source_name = source
            doc_key = source
            pages = extract_url(source)
        else:
            path = Path(source).expanduser()
            if not path.exists():
                raise ValueError(f"File not found: {path}")
            if not path.is_file():
                raise ValueError(f"That path is a folder, not a file: {path}")
            if path.suffix.lower() not in EXTRACTORS:
                raise ValueError(
                    f"Unsupported file type '{path.suffix}'. Supported: PDF, TXT, DOCX."
                )
            source_name = path.name
            doc_key = str(path.resolve())
            pages = EXTRACTORS[path.suffix.lower()](path)
    except ValueError:
        raise
    except httpx.HTTPError as e:
        raise ValueError(f"Could not download that URL: {e}") from e
    except Exception as e:
        raise ValueError(f"Could not read the document (it may be corrupted): {e}") from e

    pages = [p for p in pages if p.page_content.strip()]
    if not pages:
        raise ValueError(
            "No text could be extracted. If this is a scanned PDF (images of text), "
            "it needs OCR, which this project does not support."
        )

    for p in pages:
        p.metadata["source"] = source_name

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )
    chunks = splitter.split_documents(pages)  # metadata (source, page) is copied to each chunk

    doc_id = hashlib.sha256(doc_key.encode()).hexdigest()[:16]
    ids = []
    for i, chunk in enumerate(chunks):
        chunk.metadata["doc_id"] = doc_id
        chunk.metadata["chunk_index"] = i
        ids.append(f"{doc_id}-{i}")

    return chunks, ids


# Quick self-test:  uv run python ingestion.py <path-or-url>
if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: uv run python ingestion.py <file-or-url>")
    try:
        chunks, ids = prepare_document(sys.argv[1])
    except ValueError as e:
        sys.exit(f"Error: {e}")
    print(f"Chunks created: {len(chunks)}")
    print(f"First ID:       {ids[0]}")
    print(f"Metadata:       {chunks[0].metadata}")
    print("--- first chunk ---")
    print(re.sub(r"\n{2,}", "\n", chunks[0].page_content[:400]))