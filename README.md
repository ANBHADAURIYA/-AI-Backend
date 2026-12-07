# AI Backend — Django + Anthropic LLM + FAISS RAG

A production-ready Django REST API providing AI-powered document ingestion,
retrieval-augmented generation (RAG), and direct LLM Q&A, using Anthropic's
Claude as the language model and FAISS for vector search.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Prerequisites](#prerequisites)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Running the Server](#running-the-server)
6. [API Endpoints](#api-endpoints)
7. [Chunking Strategy](#chunking-strategy)
8. [Vector Store](#vector-store)
9. [Project Structure](#project-structure)

---

## Architecture Overview

```
Request → Django REST Framework → View
                                    ├─ AskAIView      → LLMService (Anthropic Claude)
                                    ├─ IngestDocView  → RAGService → EmbeddingService → FAISSVectorStore
                                    ├─ RAGQueryView   → FAISSVectorStore → LLMService
                                    └─ QueryHistoryView → QueryHistory (SQLite)
```

| Component | Technology |
|---|---|
| Web framework | Django 5.x + Django REST Framework |
| LLM | Anthropic Claude (`claude-sonnet-4-5`) |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`, 384 dim) |
| Vector store | FAISS (`IndexFlatL2`) persisted to disk |
| Database | SQLite (dev) |
| Authentication | JWT via `djangorestframework-simplejwt` |

---

## Prerequisites

- Python 3.10 or higher
- pip
- An Anthropic API key — get one at https://console.anthropic.com

---

## Installation

```powershell
# 1. Clone the repository
git clone <repo-url>
cd -AI-Backend

# 2. Create a virtual environment
py -m venv venv

# 3. Activate it
.\venv\Scripts\Activate.ps1        # Windows PowerShell
# source venv/bin/activate          # macOS / Linux

# 4. Install dependencies
pip install -r requirements.txt
# Note: sentence-transformers pulls PyTorch (~700 MB). Allow 5-10 minutes.

# 5. Create your .env file
copy .env.example .env
# Then open .env and fill in your ANTHROPIC_API_KEY and SECRET_KEY

# 6. Apply database migrations
python manage.py migrate

# 7. (Optional) Create a Django admin superuser
python manage.py createsuperuser
```

---

## Configuration

Edit `.env` in the project root:

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | — | Your Anthropic API key |
| `ANTHROPIC_MODEL` | No | `claude-sonnet-4-5` | Anthropic model to use |
| `SECRET_KEY` | Yes | — | Django secret key (use a long random string) |
| `DEBUG` | No | `True` | Set to `False` in production |
| `ALLOWED_HOSTS` | No | `localhost,127.0.0.1` | Comma-separated list of allowed hosts |

> **Security note:** Never commit `.env` to git. It is listed in `.gitignore`.

---

## Running the Server

```powershell
# Activate venv first if not already active
.\venv\Scripts\Activate.ps1

python manage.py runserver
# Server runs at http://127.0.0.1:8000
```

---

## API Endpoints

Base URL: `http://127.0.0.1:8000`

### Authentication

#### `POST /api/auth/register`

Create a new user account.

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "mypassword", "email": "alice@example.com"}'
```

Response:
```json
{
  "message": "User registered successfully.",
  "username": "alice",
  "access": "<JWT access token>",
  "refresh": "<JWT refresh token>"
}
```

#### `POST /api/auth/login`

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "mypassword"}'
```

Response:
```json
{"access": "<JWT access token>", "refresh": "<JWT refresh token>"}
```

#### `POST /api/auth/token/refresh`

```bash
curl -X POST http://127.0.0.1:8000/api/auth/token/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh": "<your refresh token>"}'
```

---

### `POST /api/ingest-doc`

Ingest a document: chunks the content, generates embeddings, and stores them
in the FAISS vector store. The document is also saved to the database.

```bash
curl -X POST http://127.0.0.1:8000/api/ingest-doc \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "doc1",
    "content": "Django is a high-level Python web framework that encourages rapid development and clean, pragmatic design. Built by experienced developers, it takes care of much of the hassle of web development, so you can focus on writing your app without needing to reinvent the wheel."
  }'
```

Response:
```json
{
  "status": "success",
  "document_id": "doc1",
  "chunk_count": 2
}
```

| Field | Type | Description |
|---|---|---|
| `document_id` | string | Unique identifier for the document (must not already exist) |
| `content` | string | Full text content of the document |

---

### `POST /api/ask-ai`

Send a question to the LLM. The user's prompt is wrapped in a fixed template
(it is never passed to the model unmodified) to ensure safe, structured responses.

```bash
curl -X POST http://127.0.0.1:8000/api/ask-ai \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is retrieval-augmented generation?"}'
```

Response:
```json
{
  "response": "Retrieval-Augmented Generation (RAG) is a technique that combines..."
}
```

**Prompt template used internally:**
```
You are a helpful AI assistant. Answer the following question clearly and accurately.

Question: {user_prompt}

Provide a detailed, well-structured response.
```

---

### `POST /api/rag-query`

Query ingested documents using RAG. The query is embedded, the top matching
chunks are retrieved from FAISS, and the LLM generates an answer grounded in
those chunks.

```bash
curl -X POST http://127.0.0.1:8000/api/rag-query \
  -H "Content-Type: application/json" \
  -d '{"query": "What does Django take care of for developers?"}'
```

Response:
```json
{
  "answer": "According to the documents, Django takes care of much of the hassle of web development...",
  "source_chunks": [
    {
      "document_id": "doc1",
      "chunk_text": "Django is a high-level Python web framework..."
    }
  ]
}
```

---

### `GET /api/query-history`

Returns the authenticated user's AI query history (both `ask-ai` and `rag-query`),
paginated.

**Requires:** `Authorization: Bearer <access token>`

```bash
curl http://127.0.0.1:8000/api/query-history \
  -H "Authorization: Bearer <your access token>"
```

Response:
```json
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "username": "alice",
      "query_text": "What is RAG?",
      "response_text": "...",
      "endpoint_type": "ask_ai",
      "source_chunks": [],
      "created_at": "2026-11-30T10:00:00Z"
    }
  ]
}
```

Pagination parameters: `?page=2&page_size=20` (default page_size=10, max 100).

---

## Chunking Strategy

Documents are split using a **sliding-window character-level chunker** before embedding.

| Parameter | Value | Rationale |
|---|---|---|
| Chunk size | **500 characters** | Fits cleanly in the LLM context window; granular enough for precise retrieval |
| Overlap | **50 characters** | Prevents cutting mid-sentence at chunk boundaries |
| Split order | `\n\n` → `\n` → `. ` → ` ` | Respects paragraph and sentence boundaries before falling back to whitespace |

The chunker (`api/services/rag_service.py::chunk_text`) uses a sliding window:
each chunk starts at `previous_end - overlap` to preserve context across boundaries.
The split-order heuristic scans backwards from the target endpoint to find the
nearest natural break, ensuring clean chunk boundaries wherever possible.

---

## Vector Store

| Property | Value |
|---|---|
| Library | `faiss-cpu` |
| Index type | `IndexFlatL2` (exact L2 / Euclidean nearest-neighbour) |
| Embedding model | `all-MiniLM-L6-v2` (sentence-transformers, 384 dimensions) |
| Persistence | `faiss_store/index.faiss` + `faiss_store/metadata.json` |
| Default top-k | 5 chunks per RAG query |

The FAISS index is loaded once at Django startup (`ApiConfig.ready()`) and
reused across all requests. The sidecar `metadata.json` maps each FAISS row
index to its `document_id`, `chunk_index`, and `chunk_text`, enabling the RAG
response to include human-readable source attribution.

The `faiss_store/` directory is listed in `.gitignore` because the binary index
can be regenerated by re-ingesting all source documents.

---

## Project Structure

```
-AI-Backend/
├── manage.py                   Django management script
├── requirements.txt
├── .env                        Your secrets (not committed)
├── .env.example                Template for .env
├── .gitignore
├── db.sqlite3                  SQLite database (auto-created)
├── faiss_store/                FAISS index + metadata (auto-created)
│   ├── index.faiss
│   └── metadata.json
├── config/
│   ├── settings.py             All Django settings
│   ├── urls.py                 Root URL router
│   ├── wsgi.py
│   └── asgi.py
└── api/
    ├── models.py               Document, DocumentChunk, QueryHistory
    ├── views.py                All view classes
    ├── serializers.py          Request/response schemas
    ├── urls.py                 App URL patterns
    ├── pagination.py           StandardPagination (page_size=10)
    ├── apps.py                 AppConfig + FAISS startup load
    ├── admin.py                Django admin registrations
    └── services/
        ├── llm_service.py      Anthropic Claude wrapper
        ├── embedding_service.py sentence-transformers wrapper
        ├── vector_store.py     FAISSVectorStore singleton
        └── rag_service.py      Chunking + ingest + query pipeline
```
