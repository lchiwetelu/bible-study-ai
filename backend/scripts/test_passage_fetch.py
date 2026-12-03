
from sqlalchemy.orm import Session

from bible_study_ai.database import engine
from bible_study_ai.rag.passages import fetch_passage_from_query


queries = [
    "What does Matthew 1:1 say?",
    "Read Ephesians chapter 4, verses 6 to 13",
    "Show me First John chapter 4 verse 7",
    "What does Paul say about grace?",
    "Read Revelation 99:99",
]


with Session(engine) as session:
    for query in queries:
        result = fetch_passage_from_query(
            session=session,
            query=query,
        )

        print(f"\nQuery: {query}")
        print(f"Status: {result['status']}")

        if result["reference"]:
            print(f"Reference: {result['reference']}")

        if result["passage"]:
            passage = result["passage"]

            print(
                f"{passage['book']} "
                f"{passage['chapter']} "
                f"({passage['translation']})"
            )

            for verse in passage["verses"]:
                print(f"{verse['number']}. {verse['text']}")
