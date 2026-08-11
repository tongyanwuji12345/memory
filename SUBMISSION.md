# Submission Form Draft

Copy these fields into the official submission form and replace all `[FILL ...]` placeholders.

## Basic information

**System Name:** SimpleTrace Memory  
**Version:** 0.1.0  
**Division:** Academic Methods  
**Track:** Textual Memory  
**Contact Name:** 童言 唐晋秀
**Contact Email:** 1611288870@qq.com

## Public repository

**GitHub Repository URL:** https://github.com/tongyanwuji12345/memory

**Pinned version:** v0.1.0  

## Deployment mode

GitHub / Docker reproducible deployment.

## Docker build

```bash
docker build -t simpletrace-memory:0.1.0 .
```

## Docker run

```bash
docker run --rm \
  -p 8000:8000 \
  -e MEMORY_DB_PATH=/data/memory.db \
  -v "$(pwd)/data:/data" \
  simpletrace-memory:0.1.0
```

## Endpoints

**Health:** `GET /health`  
**Add:** `POST /add`  
**Search:** `POST /search`

Base URL after local Docker deployment:

```text
http://localhost:8000
```

## Method description

SimpleTrace Memory is an original academic baseline for long-term textual memory retrieval. It stores incoming messages as immutable evidence records in SQLite and indexes them with SQLite FTS5. Search is scoped strictly by `user_id` and uses BM25 ranking to return stored evidence. The Search endpoint does not generate final answers.

## Original method / prior work disclosure

This submission is an original baseline implementation and does not reproduce or modify a named prior Agent Memory method.

Infrastructure and standard techniques used:

- SQLite
- SQLite FTS5
- BM25 lexical ranking
- FastAPI

## Models used in Add/Search

None. Version 0.1.0 does not use an LLM or embedding model.

## Reproduction notes

1. Clone the public repository.
2. Build the Docker image.
3. Run the container.
4. Verify `GET /health`.
5. Send Add requests to `POST /add`.
6. Send Search requests to `POST /search`.

## Public disclosure permission

[FILL ACCORDING TO THE FORM — e.g. repository, system name, method summary, scores]

## Notes to evaluator

The service commits each Add transaction before returning success, supports idempotent Add retries, and enforces exact `user_id` isolation during Search.
