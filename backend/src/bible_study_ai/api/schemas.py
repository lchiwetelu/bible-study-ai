from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)
    conversation_id: UUID | None = None

class ChatResponse(BaseModel):
    conversation_id: UUID
    answer: str
    sources: list[str]

class StreamEvent(BaseModel):
    event: Literal[
        "message_start",
        "status",
        "answer_delta",
        "supporting_points",
        "citations",
        "message_complete",
        "error",
    ]
    data: dict[str, Any]