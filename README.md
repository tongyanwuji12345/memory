# SimpleTrace Memory

A minimal, reproducible **Academic Methods / Textual Memory** submission for the Agent Memory Challenge.

This repository implements a memory system with:

- `POST /add` — persist memories before returning success
- `POST /search` — retrieve memory evidence scoped strictly by `user_id`
- `GET /health` — health check
- SQLite persistence
- SQLite FTS5 / BM25 lexical retrieval
- Docker deployment
- Idempotent Add handling by `request_id + message_index`
- No answer generation inside Search

> This is an original baseline implementation intended to be easy to reproduce and extend. It does not reproduce a named external Agent Memory method.

## 1. Repository layout

```text
.
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── models.py
│   └── store.py
├── tests/
│   └── test_api.py
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── LICENSE
├── METHOD.md
├── README.md
├── SUBMISSION.md
└── requirements.txt
```

## 2. Quick start with Docker

Build:

```bash
docker build -t simpletrace-memory:0.1.0 .
```

Run:

```bash
docker run --rm \
  -p 8000:8000 \
  -e MEMORY_DB_PATH=/data/memory.db \
  -v "$(pwd)/data:/data" \
  simpletrace-memory:0.1.0
```

Health check:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{"status":"ok"}
```

## 3. API

### POST /add

Example:

```bash
curl -X POST http://localhost:8000/add \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "eval:run_demo:sample:0:chunk:0",
    "messages": [
      {
        "role": "user",
        "timestamp": 1704067200000,
        "content": "My cat is named Snowy and is allergic to chicken."
      }
    ],
    "user_id": "eval:run_demo:user:0",
    "session_id": "eval:run_demo:session:0"
  }'
```

Response:

```json
{
  "success": true,
  "request_id": "eval:run_demo:sample:0:chunk:0",
  "user_id": "eval:run_demo:user:0",
  "session_id": "eval:run_demo:session:0"
}
```

`/add` writes the memory transactionally before returning success. If the same `request_id` is retried, duplicate message rows are ignored.

### POST /search

Example:

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What food should Snowy avoid?",
    "options": [
      "Chicken",
      "Beef",
      "Fish"
    ],
    "user_id": "eval:run_demo:user:0",
    "top_k": 100
  }'
```

Example response:

```json
{
  "data": [
    {
      "id": "mem_...",
      "content": "My cat is named Snowy and is allergic to chicken.",
      "score": 1.0,
      "created_at": "2026-08-11T00:00:00+00:00"
    }
  ]
}
```

Important behavior:

- Search is restricted to the exact `user_id` in the request.
- Search returns stored memory evidence only.
- Search does not generate, synthesize, or disguise a final answer as memory.
- `top_k` is capped at 100.

### GET /health

```bash
curl http://localhost:8000/health
```

## 4. Local development

Python 3.11+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 5. Tests

```bash
pytest -q
```

The tests cover:

- health endpoint
- add/search round trip
- immediate search after add
- user isolation
- idempotent add behavior

## 6. Persistence

Default local path:

```text
./data/memory.db
```

Set a custom path with:

```bash
MEMORY_DB_PATH=/data/memory.db
```

The Docker example mounts `/data` as a persistent volume.

## 7. Method summary

The system stores each input message as an immutable evidence record. Retrieval uses SQLite FTS5 with BM25 ranking. The current version deliberately avoids LLM-based extraction or answer generation so the baseline is deterministic, reproducible, and easy to audit.

See [METHOD.md](METHOD.md) for details.

## 8. Reproducibility

Recommended submission steps:

1. Create a public GitHub repository.
2. Upload all files in this repository.
3. Run `pytest -q`.
4. Run the Docker build/run commands above.
5. Verify `/health`, `/add`, and `/search`.
6. Commit the final version.
7. Create a release tag such as `v0.1.0`.
8. Put the exact Git commit SHA / release tag into the competition submission form.
9. Complete the fields in [SUBMISSION.md](SUBMISSION.md) and copy them into the official application.

## 9. License

MIT. See [LICENSE](LICENSE).
