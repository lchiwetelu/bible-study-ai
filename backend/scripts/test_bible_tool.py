
import json

from bible_study_ai.agent.tools import fetch_bible_passage


queries = [
    "What does Matthew 1:1 say?",
    "Read Ephesians chapter 4, verses 6 to 13",
    "What does Paul say about grace?",
    "Read Revelation 99:99",
]


for query in queries:
    result = fetch_bible_passage.invoke({"query": query})
    parsed = json.loads(result)

    print(f"\nQuery: {query}")
    print(f"Status: {parsed['status']}")

    if parsed.get("passage"):
        passage = parsed["passage"]

        print(
            f"{passage['book']} "
            f"{passage['chapter']} "
            f"({passage['translation']})"
        )

        for verse in passage["verses"]:
            print(f"{verse['number']}. {verse['text']}")
