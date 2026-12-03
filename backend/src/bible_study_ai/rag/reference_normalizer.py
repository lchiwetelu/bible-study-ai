
import ollama

from pydantic import BaseModel, Field


class NormalizedReference(BaseModel):
    reference: str | None = Field(
        description=(
            "The explicitly mentioned Bible reference in canonical format, "
            "for example 'Matthew 1:1' or 'Ephesians 4:6-13'. "
            "Return null if no explicit Bible reference is present."
        )
    )


REFERENCE_NORMALIZATION_PROMPT = """
You are a Bible reference normalization assistant.

Your task is to extract and normalize Bible references from user queries.

Return references in this canonical format:

- Individual verse: Matthew 1:1
- Verse range: Ephesians 4:6-13
- Numbered books: 1 John 4:7
- Chapter and verse: Psalm 23:1

Instructions:

1. Extract only Bible references explicitly mentioned by the user.
2. Normalize abbreviated book names to their full canonical names.
3. Normalize written numbers where necessary.
   For example, 'First John' becomes '1 John'.
4. Normalize expressions such as 'chapter 4, verse 6'
   into '4:6'.
5. Normalize verse ranges using a hyphen.
6. Preserve the exact chapter and verse numbers supplied by the user.
7. Never invent, infer, or suggest a Bible reference.
8. If the user asks a general biblical question without
   specifying a reference, return null.
9. If the reference is ambiguous or incomplete, return null.
10. Do not answer the user's question.
11. Return only the structured output requested.
"""


def normalize_reference(query: str) -> str | None:
    """Extract and normalize an explicit Bible reference from a query."""

    response = ollama.chat(
        model="qwen3:4b",
        messages=[
            {
                "role": "system",
                "content": REFERENCE_NORMALIZATION_PROMPT,
            },
            {
                "role": "user",
                "content": query,
            },
        ],
        format=NormalizedReference.model_json_schema(),
        options={"temperature": 0},
        think=False,
    )

    result = NormalizedReference.model_validate_json(
        response.message.content
    )

    reference = result.reference

    if reference is None or reference.strip().lower() in {"null", "none", ""}:
        return None

    return reference.strip()
