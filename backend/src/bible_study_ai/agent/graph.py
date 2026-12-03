
from langgraph.graph import END, START, StateGraph

from bible_study_ai.agent.nodes import (
    expand_context,
    generate_answer,
    rerank_passages,
    retrieve_passages,
    transform_query,
)
from bible_study_ai.agent.passage_nodes import (
    fetch_exact_passage_node,
    normalize_reference_node,
    route_after_normalization,
)
from bible_study_ai.agent.state import AgentState


def build_graph():
    builder = StateGraph(AgentState)

    # Exact passage retrieval
    builder.add_node(
        "normalize_reference",
        normalize_reference_node,
    )
    builder.add_node(
        "fetch_exact_passage",
        fetch_exact_passage_node,
    )

    # Existing semantic RAG pipeline
    builder.add_node("transform_query", transform_query)
    builder.add_node("retrieve_passages", retrieve_passages)
    builder.add_node("rerank_passages", rerank_passages)
    builder.add_node("expand_context", expand_context)
    builder.add_node("generate_answer", generate_answer)

    builder.add_edge(START, "normalize_reference")

    builder.add_conditional_edges(
        "normalize_reference",
        route_after_normalization,
        {
            "fetch_exact_passage": "fetch_exact_passage",
            "transform_query": "transform_query",
        },
    )

    builder.add_edge("fetch_exact_passage", END)

    builder.add_edge("transform_query", "retrieve_passages")
    builder.add_edge("retrieve_passages", "rerank_passages")
    builder.add_edge("rerank_passages", "expand_context")
    builder.add_edge("expand_context", "generate_answer")
    builder.add_edge("generate_answer", END)

    return builder.compile()
