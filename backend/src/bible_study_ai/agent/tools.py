
import json

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from bible_study_ai.database import engine
from bible_study_ai.rag.passages import fetch_passage_by_reference


@tool
def fetch_bible_passage(reference: str) -> str:
    """
    Retrieve an exact Bible passage from the WEB translation.

    Accepts a canonical Bible reference such as:
    - Matthew 1:1
    - Ephesians 4:6-13
    - 1 John 4:7
    """

    try:
        with Session(engine) as session:
            passage = fetch_passage_by_reference(
                session=session,
                reference=reference,
            )

        if passage is None:
            result = {
                "status": "not_found",
                "reference": reference,
                "passage": None,
            }
        else:
            result = {
                "status": "success",
                "reference": reference,
                "passage": passage,
            }

        return json.dumps(result, ensure_ascii=False)

    except ValueError as error:
        return json.dumps(
            {
                "status": "invalid_reference",
                "reference": reference,
                "passage": None,
                "message": str(error),
            },
            ensure_ascii=False,
        )
