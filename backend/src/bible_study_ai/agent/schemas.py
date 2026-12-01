from pydantic import BaseModel, Field


class QueryTransformation(BaseModel):
    search_queries: list[str] = Field(
        min_length=1,
        max_length=2,
        description="Two alternative search queries that preserve the user's original intent.",
    )


class PassageScore(BaseModel):
    id: str = Field(description="The exact ID of the retrieved passage.")
    score: int = Field(
        ge=0,
        le=5,
        description="How relevant the passage is to answering the original question.",
    )


class PassageReranking(BaseModel):
    passages: list[PassageScore]


class ScriptureCitation(BaseModel):
    reference: str = Field(
        description="A Bible reference that directly supports the answer."
    )


class SupportingPoint(BaseModel):
    claim: str = Field(
        description="A specific biblical teaching or practical application."
    )
    references: list[str] = Field(
        min_length=1,
        description="One or more exact Bible references supporting this claim."
    )


class GeneratedAnswer(BaseModel):
    answer: str = Field(
        description="A coherent answer that synthesizes the supporting points."
    )
    points: list[SupportingPoint] = Field(
        description="Distinct biblical teachings or practical applications, each supported by scripture."
    )
    citations: list[ScriptureCitation] = Field(
        description="All Bible passages used as evidence in the answer."
    )
    sufficient_evidence: bool = Field(
        description="Whether the supplied passages adequately answer the question."
    )