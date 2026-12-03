
import json

from bible_study_ai.agent.state import AgentState
from bible_study_ai.agent.tools import fetch_bible_passage
from bible_study_ai.rag.reference_normalizer import normalize_reference


def normalize_reference_node(state: AgentState) -> dict:
    """Extract an explicit Bible reference from the user's query."""

    reference = normalize_reference(state["original_query"])

    return {
        "normalized_reference": reference,
    }


def route_after_normalization(state: AgentState) -> str:
    """Choose exact passage retrieval or semantic RAG."""

    if state.get("normalized_reference"):
        return "fetch_exact_passage"

    return "transform_query"


def fetch_exact_passage_node(state: AgentState) -> dict:
    """Fetch an explicitly referenced passage using the PostgreSQL tool."""

    reference = state["normalized_reference"]

    raw_result = fetch_bible_passage.invoke(
        {"reference": reference}
    )

    result = json.loads(raw_result)

    answer_text = ""

    if result["status"] == "success":
        passage = result["passage"]

        reference_text = (
            f"{passage['book']} "
            f"{passage['chapter']}"
        )

        verses_text = "\n".join(
            f"{verse['number']}. {verse['text']}"
            for verse in passage["verses"]
        )

        answer_text = (
            f"{reference_text} ({passage['translation']})\n\n"
            f"{verses_text}"
        )

    elif result["status"] == "not_found":
        answer_text = (
            f"I couldn't find {reference} in the WEB translation."
        )

    else:
        answer_text = (
            f"I couldn't retrieve {reference}: "
            f"{result.get('message', 'Invalid reference.')}"
        )

    answer = {
        "answer": answer_text,
        "points": [],
        "citations": (
            [{"reference": reference}]
            if result["status"] == "success"
            else []
        ),
        "sufficient_evidence": result["status"] == "success",
    }

    return {
        "passage_result": result,
        "search_queries": [],
        "retrieved_passages": [],
        "expanded_passages": [],
        "answer": answer,
    }
