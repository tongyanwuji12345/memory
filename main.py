from fastapi import FastAPI

from .models import AddRequest, AddResponse, SearchRequest, SearchResponse
from .store import add_memories, init_db, search_memories


app = FastAPI(
    title="SimpleTrace Memory",
    version="0.1.0",
    description="Academic Agent Memory baseline with Add/Search/Health APIs.",
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/add", response_model=AddResponse)
def add(req: AddRequest) -> AddResponse:
    # The transaction is fully committed before success is returned.
    add_memories(req)
    return AddResponse(
        success=True,
        request_id=req.request_id,
        user_id=req.user_id,
        session_id=req.session_id,
    )


@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest) -> SearchResponse:
    items = search_memories(
        user_id=req.user_id,
        query=req.query,
        options=req.options,
        top_k=req.top_k,
    )
    return SearchResponse(data=items)
