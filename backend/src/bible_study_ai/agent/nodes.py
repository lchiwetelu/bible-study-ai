
import ollama

from bible_study_ai.agent.prompts import (
    ANSWER_GENERATION_PROMPT,
    PASSAGE_RERANKING_PROMPT,
    QUERY_TRANSFORMATION_PROMPT,
)
from bible_study_ai.agent.schemas import (
    GeneratedAnswer,
    PassageReranking,
    QueryTransformation,
    ScriptureCitation,
)
from bible_study_ai.agent.state import AgentState
from bible_study_ai.rag.citations import is_reference_covered
from bible_study_ai.rag.context_expansion import expand_passage_context
from bible_study_ai.rag.vector_store import VectorStore


def transform_query(state: AgentState) -> dict:
    """Generate retrieval-friendly search queries using Qwen3."""

    response = ollama.chat(
        model="qwen3:4b",
        messages=[
            {"role": "system", "content": QUERY_TRANSFORMATION_PROMPT},
            {"role": "user", "content": state["original_query"]},
        ],
        format=QueryTransformation.model_json_schema(),
        options={"temperature": 0},
        think=False,
    )

    result = QueryTransformation.model_validate_json(
        response.message.content
    )

    return {"search_queries": result.search_queries}


def retrieve_passages(state: AgentState) -> dict:
    """Retrieve passages and report per-query retrieval diagnostics."""

    vector_store = VectorStore()
    retrieved = {}

    search_queries = [
        ("Original query", state["original_query"]),
        *[
            (f"Transformed query {index}", query)
            for index, query in enumerate(
                state["search_queries"][:2], start=1
            )
        ],
    ]

    print("\n" + "=" * 70)
    print("RETRIEVAL DIAGNOSTICS")
    print("=" * 70)

    for label, query in search_queries:
        results = vector_store.search(query, n_results=10)

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        query_passages = set()

        print(f"\n{label}: {query}")
        print("-" * 70)

        for document, metadata, distance in zip(
            documents, metadatas, distances
        ):
            passage_id = (
                f"{metadata['translation']}:"
                f"{metadata['book']}:"
                f"{metadata['chapter']}:"
                f"{metadata['start_verse']}-"
                f"{metadata['end_verse']}"
            )

            reference = (
                f"{metadata['book']} "
                f"{metadata['chapter']}:"
                f"{metadata['start_verse']}-"
                f"{metadata['end_verse']}"
            )

            query_passages.add(passage_id)

            print(f"{reference} | Distance: {distance:.4f}")

            if (
                passage_id not in retrieved
                or distance < retrieved[passage_id]["distance"]
            ):
                retrieved[passage_id] = {
                    "id": passage_id,
                    "text": document,
                    "metadata": metadata,
                    "distance": distance,
                }

        print(f"Unique passages from this query: {len(query_passages)}")

    passages = sorted(
        retrieved.values(),
        key=lambda passage: passage["distance"],
    )

    print("\n" + "-" * 70)
    print("COMBINED RETRIEVAL SUMMARY")
    print("-" * 70)
    print(f"Queries executed: {len(search_queries)}")
    print(f"Maximum possible results: {len(search_queries) * 5}")
    print(f"Unique passages after deduplication: {len(passages)}")

    return {"retrieved_passages": passages}


def rerank_passages(state: AgentState) -> dict:
    """Score retrieved passages against the user's original question."""

    passages = state["retrieved_passages"]

    if not passages:
        return {"retrieved_passages": []}

    passages_for_ranking = [
        {
            "id": passage["id"],
            "text": passage["text"],
        }
        for passage in passages
    ]

    response = ollama.chat(
        model="qwen3:4b",
        messages=[
            {"role": "system", "content": PASSAGE_RERANKING_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Original question:\n{state['original_query']}\n\n"
                    f"Passages to evaluate:\n{passages_for_ranking}"
                ),
            },
        ],
        format=PassageReranking.model_json_schema(),
        options={"temperature": 0},
        think=False,
    )

    result = PassageReranking.model_validate_json(
        response.message.content
    )

    scores = {
        item.id: item.score
        for item in result.passages
    }

    reranked = []

    for passage in passages:
        passage["relevance_score"] = scores.get(passage["id"], 0)
        reranked.append(passage)

    reranked.sort(
        key=lambda passage: (
            -passage["relevance_score"],
            passage["distance"],
        )
    )

    return {"retrieved_passages": reranked}


def expand_context(state: AgentState) -> dict:
    """Expand relevant passages with surrounding verses."""

    relevant_passages = [
        passage
        for passage in state["retrieved_passages"]
        if passage["relevance_score"] >= 3
    ]

    expanded_passages = [
        expand_passage_context(passage, window=2)
        for passage in relevant_passages
    ]

    return {"expanded_passages": expanded_passages}


def generate_answer(state: AgentState) -> dict:
    """Generate a scripture-grounded answer using Qwen3."""

    passages = state["expanded_passages"]

    if not passages:
        return {
            "answer": {
                "answer": "I couldn't find relevant Bible passages to answer this question.",
                "points": [],
                "citations": [],
                "sufficient_evidence": False,
            }
        }

    passages_for_generation = [
        {
            "reference": (
                f"{passage['metadata']['book']} "
                f"{passage['metadata']['chapter']}:"
                f"{passage['context_start_verse']}-"
                f"{passage['context_end_verse']}"
            ),
            "text": passage["context_text"],
        }
        for passage in passages
    ]

    valid_references = {
        passage["reference"]
        for passage in passages_for_generation
    }

    print("\nANSWER GENERATION INPUT")
    print(f"Number of passages: {len(passages_for_generation)}")
    print(
        "Total passage characters:",
        sum(len(passage["text"]) for passage in passages_for_generation),
    )

    response = ollama.chat(
        model="qwen3:4b",
        messages=[
            {
                "role": "system",
                "content": ANSWER_GENERATION_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    f"Question:\n{state['original_query']}\n\n"
                    f"Bible passages:\n{passages_for_generation}"
                ),
            },
        ],
        format=GeneratedAnswer.model_json_schema(),
        options={
            "temperature": 0,
            "num_predict": 2048,
        },
        think=False,
    )

    print("\nRAW MODEL RESPONSE")
    print(repr(response.message.content))

    print("\nGENERATION STATISTICS")
    print(f"Done reason: {response.done_reason}")
    print(f"Prompt tokens: {response.prompt_eval_count}")
    print(f"Generated tokens: {response.eval_count}")

    result = GeneratedAnswer.model_validate_json(
        response.message.content
    )

    valid_points = []
    invalid_references = []

    for point in result.points:
        point_references = [
            reference
            for reference in point.references
            if is_reference_covered(reference, valid_references)
        ]

        invalid_references.extend(
            reference
            for reference in point.references
            if not is_reference_covered(reference, valid_references)
        )

        if point_references:
            valid_points.append({
                "claim": point.claim,
                "references": point_references,
            })

    if invalid_references:
        print("\nREJECTED REFERENCES")
        for reference in invalid_references:
            print(f"- {reference}")

    citation_references = sorted({
        reference
        for point in valid_points
        for reference in point["references"]
    })

    answer = result.model_dump()

    answer["points"] = valid_points

    answer["citations"] = [
        ScriptureCitation(reference=reference).model_dump()
        for reference in citation_references
    ]

    return {"answer": answer}
