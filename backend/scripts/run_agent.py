
from bible_study_ai.agent.graph import build_graph


def main():
    graph = build_graph()

    result = graph.invoke({
        "original_query": "Did the bible say we must love our enemies?",
        "search_queries": [],
        "retrieved_passages": [],
        "expanded_passages": [],
        "answer": {},
    })

    print("\nOriginal question:")
    print(result["original_query"])

    reference = result.get("normalized_reference")

    if reference:
        print("\n" + "=" * 70)
        print("EXACT PASSAGE RETRIEVAL")
        print("=" * 70)

        passage_result = result["passage_result"]
        print(f"Normalized reference: {reference}")
        print(f"Retrieval status: {passage_result['status']}")

    else:
        print("\n" + "=" * 70)
        print("SEMANTIC RAG RETRIEVAL")
        print("=" * 70)

        print("\nGenerated search queries:")
        for index, query in enumerate(
            result["search_queries"], start=1
        ):
            print(f"{index}. {query}")

        print("\n" + "=" * 70)
        print("RETRIEVED PASSAGES AFTER RERANKING")
        print("=" * 70)

        for index, passage in enumerate(
            result["retrieved_passages"], start=1
        ):
            metadata = passage["metadata"]

            passage_reference = (
                f"{metadata['book']} "
                f"{metadata['chapter']}:"
                f"{metadata['start_verse']}-"
                f"{metadata['end_verse']}"
            )

            print(f"\n{index}. {passage_reference}")
            print(
                f"   Relevance score: "
                f"{passage['relevance_score']}/5"
            )
            print(
                f"   Vector distance: "
                f"{passage['distance']:.4f}"
            )
            print(f"   Text: {passage['text']}")

        print("\n" + "=" * 70)
        print("RETRIEVAL SUMMARY")
        print("=" * 70)

        print(
            f"Retrieved passages: "
            f"{len(result['retrieved_passages'])}"
        )
        print(
            f"Expanded passages: "
            f"{len(result['expanded_passages'])}"
        )

    answer = result["answer"]

    print("\n" + "=" * 70)
    print("ANSWER")
    print("=" * 70)

    print(answer["answer"])

    if answer["points"]:
        print("\nSupporting points:")
        for point in answer["points"]:
            print(f"- {point['claim']}")
            for scripture_reference in point["references"]:
                print(f"  Scripture: {scripture_reference}")

    if answer["citations"]:
        print("\nScripture references:")
        for citation in answer["citations"]:
            print(f"- {citation['reference']}")

    print(
        f"\nSufficient evidence: "
        f"{answer['sufficient_evidence']}"
    )


if __name__ == "__main__":
    main()
