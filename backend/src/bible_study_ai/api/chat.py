
import json
from uuid import uuid4

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from bible_study_ai.agent.graph import build_graph
from bible_study_ai.api.schemas import ChatRequest

router = APIRouter()

graph = build_graph()


def format_sse(event: str, data: dict) -> str:
    """Format a Server-Sent Event."""
    payload = json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


def stream_text(text: str, chunk_size: int = 40):
    """Split answer text into smaller chunks for progressive delivery."""
    for index in range(0, len(text), chunk_size):
        yield text[index:index + chunk_size]


@router.post(
    "/chat/stream",
    summary="Stream a Bible study response",
    description="""
Submit a Bible-related question and receive the response as a
Server-Sent Events (SSE) stream.

The endpoint supports both:
- Semantic retrieval for general Bible questions.
- Exact passage retrieval when an explicit Bible reference is provided.

### SSE event types

Events are delivered in the following format:

`event: <event_name>`
`data: <JSON payload>`

The supported events are:

- **message_start**: Starts a response and provides the conversation ID.
- **status**: Reports the current processing stage.
- **answer_delta**: Contains a chunk of the generated answer text.
- **supporting_points**: Contains the structured supporting points.
- **citations**: Contains the Bible references supporting the answer.
- **message_complete**: Signals completion and provides evidence sufficiency.
- **error**: Reports an error encountered during processing.

The answer is currently generated and validated before being
delivered in chunks. Answer chunks are not streamed directly
from the language model.
    """,
    response_class=StreamingResponse,
    response_model=None,
    responses={
        200: {
            "description": "Successful SSE response stream.",
            "content": {
                "text/event-stream": {
                    "schema": {
                        "type": "string",
                    },
                    "example": (
                        'event: message_start\n'
                        'data: {"conversation_id": "7ef77818-67a2-468f-bcd0-e8a613609e8d"}\n\n'
                        'event: status\n'
                        'data: {"stage": "retrieving_passages", "message": "Searching relevant Bible passages..."}\n\n'
                        'event: answer_delta\n'
                        'data: {"text": "The Bible teaches..."}\n\n'
                        'event: message_complete\n'
                        'data: {"conversation_id": "7ef77818-67a2-468f-bcd0-e8a613609e8d", "sufficient_evidence": true}\n\n'
                    ),
                }
            },
        },
        422: {
            "description": "Request validation error.",
        },
    },
)
async def chat(request: ChatRequest):
    conversation_id = request.conversation_id or uuid4()

    async def event_stream():
        try:
            yield format_sse(
                "message_start",
                {"conversation_id": str(conversation_id)},
            )

            yield format_sse(
                "status",
                {
                    "stage": "processing",
                    "message": "Understanding your question...",
                },
            )

            answer = None

            stage_messages = {
                "normalize_reference": (
                    "normalizing_reference",
                    "Checking for an explicit Bible reference...",
                ),
                "transform_query": (
                    "transforming_query",
                    "Preparing your question for Scripture search...",
                ),
                "retrieve_passages": (
                    "retrieving_passages",
                    "Searching relevant Bible passages...",
                ),
                "rerank_passages": (
                    "reranking_passages",
                    "Evaluating retrieved passages...",
                ),
                "expand_context": (
                    "expanding_context",
                    "Gathering surrounding Scripture context...",
                ),
                "fetch_exact_passage": (
                    "fetching_passage",
                    "Retrieving the requested Bible passage...",
                ),
                "generate_answer": (
                    "generating_answer",
                    "Preparing your answer...",
                ),
            }

            async for update in graph.astream(
                {"original_query": request.question},
                stream_mode="updates",
            ):
                for node_name, node_update in update.items():

                    if node_name in stage_messages:
                        stage, message = stage_messages[node_name]

                        yield format_sse(
                            "status",
                            {
                                "stage": stage,
                                "message": message,
                            },
                        )

                    if node_name in {
                        "fetch_exact_passage",
                        "generate_answer",
                    }:
                        answer = node_update.get("answer")

            if answer is None:
                raise RuntimeError(
                    "The agent completed without producing an answer."
                )

            answer_text = answer["answer"]

            for chunk in stream_text(answer_text):
                yield format_sse(
                    "answer_delta",
                    {"text": chunk},
                )

            yield format_sse(
                "supporting_points",
                {"points": answer.get("points", [])},
            )

            yield format_sse(
                "citations",
                {"citations": answer.get("citations", [])},
            )

            yield format_sse(
                "message_complete",
                {
                    "conversation_id": str(conversation_id),
                    "sufficient_evidence": answer.get(
                        "sufficient_evidence",
                        False,
                    ),
                },
            )

        except Exception as error:
            yield format_sse(
                "error",
                {"message": str(error)},
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
