from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class MemoryMessage(BaseModel):
    model_config = ConfigDict(extra="allow")

    role: str
    content: str
    timestamp: Any | None = None


class AddRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    request_id: str
    messages: list[MemoryMessage]
    user_id: str
    session_id: str


class AddResponse(BaseModel):
    success: bool
    request_id: str
    user_id: str
    session_id: str


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    query: str
    options: list[str] | None = None
    user_id: str
    top_k: int = Field(default=100, ge=1)


class SearchItem(BaseModel):
    id: str
    content: str
    score: float | None = None
    created_at: str | None = None


class SearchResponse(BaseModel):
    data: list[SearchItem]
