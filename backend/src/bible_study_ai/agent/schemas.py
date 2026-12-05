
from pydantic import BaseModel, Field


class QueryTransformation(BaseModel):
    search_queries: list[str] = Field(
        min_length=1,
        max_length=2,
        description="Alternative search queries that preserve the user's original intent while exploring different retrieval perspectives.",
    )


class PassageScore(BaseModel):
    id: str = Field(
        description="The exact ID of the retrieved passage."
    )
    score: int = Field(
        ge=0,
        le=5,
        description="How relevant the passage is to answering the original question.",
    )


class PassageReranking(BaseModel):
    passages: list[PassageScore]


class ScriptureCitation(BaseModel):
    reference: str = Field(
        description="An exact Bible reference supported by the supplied passages."
    )


class SupportingPoint(BaseModel):
    claim: str = Field(
        description=(
            "A distinct biblical teaching or perspective that contributes "
            "meaningfully to answering the user's question. Avoid repeating "
            "another supporting point."
        )
    )
    references: list[str] = Field(
        min_length=1,
        description=(
            "Exact Bible references from the supplied passages that directly "
            "support this particular teaching."
        )
    )


class GeneratedAnswer(BaseModel):
    answer: str = Field(
        description=(
            "A coherent answer that synthesizes the distinct biblical "
            "teachings supported by the supplied passages."
        )
    )
    points: list[SupportingPoint] = Field(
        description=(
            "Distinct biblical teachings or perspectives identified across "
            "the supplied passages. Each point must contribute a different "
            "insight and have directly supporting references."
        )
    )
    citations: list[ScriptureCitation] = Field(
        description=(
            "The Bible references supporting the answer. These must be "
            "drawn from the supplied passages."
        )
    )
    sufficient_evidence: bool = Field(
        description=(
            "Whether the supplied passages provide enough relevant evidence "
            "to answer the user's question meaningfully."
        )
    )
