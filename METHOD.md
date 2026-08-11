# Method Card

## System name

SimpleTrace Memory

## Version

0.1.0

## Division

Academic Methods

## Intended track

Textual Memory

## Method provenance

This repository is an original baseline implementation created for reproducible Agent Memory evaluation.

It does **not** claim to reproduce or modify a named prior Agent Memory method.

Core building blocks are standard infrastructure / information-retrieval components:

- SQLite for persistence
- SQLite FTS5 for full-text indexing
- BM25 ranking exposed by SQLite FTS5
- FastAPI for the HTTP wrapper

No external proprietary memory SDK is required.

## Memory representation

Each input message is stored as a memory evidence record with:

- memory ID
- `user_id`
- `session_id`
- `request_id`
- message index
- role
- source timestamp
- original content
- insertion timestamp

The original `content` is preserved. Search results return this stored evidence text rather than an LLM-generated answer.

## Add behavior

`POST /add`:

1. validates the incoming request;
2. writes all messages in one SQLite transaction;
3. updates the FTS5 index through SQLite triggers;
4. commits before returning success;
5. echoes `request_id`, `user_id`, and `session_id`.

A uniqueness constraint on `(request_id, message_index)` makes retries idempotent.

## Search behavior

`POST /search`:

1. builds a lexical query from the question and optional answer options;
2. searches the FTS5 index;
3. filters every result by exact `user_id`;
4. ranks matching evidence by BM25;
5. returns at most 100 stored memories.

When lexical parsing produces no usable search terms, the system falls back to the most recent memories for the requested user.

## User isolation

Every search is executed with an exact SQL `user_id = ?` filter. No cross-user retrieval is permitted.

## Models used

No LLM is used in Add or Search in version 0.1.0.

No embedding model is used in version 0.1.0.

## Known limitations

This baseline does not yet perform:

- semantic embedding retrieval;
- entity linking;
- temporal normalization;
- memory consolidation;
- contradiction resolution;
- preference state updates;
- graph retrieval;
- learned reranking.

These are natural extensions for future versions.
