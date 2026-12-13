"""RAG: search the documents in knowledge/ and return the most relevant passages.

Steps (each one is a small function below):
  1. load_documents   - read PDFs / text files, page by page
  2. make_chunks      - cut the text into overlapping pieces of about 150 words
  3. embed            - turn each piece into a list of numbers (Gemini embeddings)
  4. build_index      - save the chunks and their numbers in knowledge/index.json
  5. search           - embed the question, find the most similar chunks (cosine similarity)
"""

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from pypdf import PdfReader

KNOWLEDGE = Path(__file__).resolve().parent.parent / "knowledge"
INDEX_FILE = KNOWLEDGE / "index.json"
CHUNK_WORDS = 150      # size of each piece
STEP_WORDS = 120       # each piece starts 120 words after the previous (30 words overlap)
TOP_K = 3              # how many passages to return
MIN_SCORE = 0.5        # below this similarity we say "no relevant passage" (tune with tests/try_rag.py)

_cache = {}            # keeps the loaded index in memory


# ---------- 1. load ----------

def document_files():
    return sorted(p for p in KNOWLEDGE.glob("*") if p.suffix.lower() in (".pdf", ".txt", ".md"))


def load_documents():
    """Return a list of (source_name, page_number, text)."""
    pages = []
    for path in document_files():
        name = path.stem.replace("_", " ")
        try:
            if path.suffix.lower() == ".pdf":
                for number, page in enumerate(PdfReader(path).pages, start=1):
                    pages.append((name, number, page.extract_text() or ""))
            else:
                pages.append((name, 1, path.read_text(encoding="utf-8")))
        except Exception as error:
            print(f"Skipped {path.name}: {type(error).__name__}")
    return pages


# ---------- 2. chunk ----------

def make_chunks(pages):
    chunks = []
    for source, page, text in pages:
        words = text.split()
        for start in range(0, len(words), STEP_WORDS):
            piece = words[start:start + CHUNK_WORDS]
            if len(piece) >= 30:  # ignore tiny leftovers
                chunks.append({"source": source, "page": page, "text": " ".join(piece)})
    return chunks


# ---------- 3. embed ----------

def embed(texts, task_type):
    """Ask Gemini for embeddings. task_type: RETRIEVAL_DOCUMENT or RETRIEVAL_QUERY."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise ValueError("Set GEMINI_API_KEY in .env.")
    model = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
    vectors = []
    for start in range(0, len(texts), 20):
        batch = texts[start:start + 20]
        body = {"requests": [{"model": f"models/{model}", "content": {"parts": [{"text": t}]},
                              "taskType": task_type, "outputDimensionality": 768} for t in batch]}
        request = urllib.request.Request(
            url, data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "x-goog-api-key": key})
        for attempt in range(3):  # free tier can say "too many requests": wait and retry
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    vectors += [item["values"] for item in json.load(response)["embeddings"]]
                break
            except urllib.error.HTTPError as error:
                if error.code == 429 and attempt < 2:
                    time.sleep(30)
                else:
                    raise
        time.sleep(1)
    return vectors


# ---------- 4. index ----------

def signature():
    """Changes whenever a document is added, removed or replaced."""
    return [f"{p.name}:{p.stat().st_size}" for p in document_files()]


def build_index():
    chunks = make_chunks(load_documents())
    if not chunks:
        raise ValueError("No readable text found in knowledge/.")
    vectors = embed([c["text"] for c in chunks], "RETRIEVAL_DOCUMENT")
    for chunk, vector in zip(chunks, vectors):
        chunk["vector"] = vector
    INDEX_FILE.write_text(json.dumps({"signature": signature(), "chunks": chunks}), encoding="utf-8")
    _cache.clear()
    return len(chunks)


def load_index():
    """Return (chunks, matrix). Rebuild the index if the documents changed."""
    if "matrix" in _cache and _cache["signature"] == signature():
        return _cache["chunks"], _cache["matrix"]
    saved = json.loads(INDEX_FILE.read_text(encoding="utf-8")) if INDEX_FILE.exists() else {}
    if saved.get("signature") != signature():
        build_index()
        saved = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    matrix = np.array([c["vector"] for c in saved["chunks"]], dtype=float)
    matrix = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)  # so a dot product = cosine similarity
    _cache.update(signature=saved["signature"], chunks=saved["chunks"], matrix=matrix)
    return _cache["chunks"], matrix


# ---------- 5. search ----------

def search(question):
    """Tool: return the most relevant document passages for a question."""
    if not document_files():
        return {"status": "no_documents", "detail": "The knowledge base has no documents yet."}
    try:
        chunks, matrix = load_index()
        query = np.array(embed([question], "RETRIEVAL_QUERY")[0], dtype=float)
    except (urllib.error.URLError, ValueError, OSError) as error:
        return {"status": "error", "detail": f"Document search is unavailable right now ({type(error).__name__})."}
    scores = matrix @ (query / np.linalg.norm(query))
    best = np.argsort(scores)[::-1][:TOP_K]
    passages = [{"source": chunks[i]["source"], "page": chunks[i]["page"],
                 "score": round(float(scores[i]), 2), "text": chunks[i]["text"]}
                for i in best if scores[i] >= MIN_SCORE]
    if not passages:
        return {"status": "no_match", "detail": "No passage in the documents is relevant enough to answer this."}
    return {"status": "ok", "type": "document_passages", "passages": passages}
