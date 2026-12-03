
from typing import TypedDict


class AgentState(TypedDict):
    original_query: str
    normalized_reference: str | None
    passage_result: dict
    search_queries: list[str]
    retrieved_passages: list[dict]
    expanded_passages: list[dict]
    answer: dict
