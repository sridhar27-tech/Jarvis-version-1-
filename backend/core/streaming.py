"""
Server-Sent Events (SSE) Streaming Helpers for JARVIS v2.1
"""

import json
from typing import AsyncGenerator, Iterable


def format_sse_event(data: dict, event: str = "message") -> str:
    """Format a dictionary payload as an SSE frame."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def chunk_text(text: str, chunk_size: int = 24) -> Iterable[str]:
    """Yield text in word-friendly chunks for progressive streaming."""
    if not text:
        return []
    words = text.split(" ")
    chunks = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > chunk_size and current:
            chunks.append(current + " ")
            current = word
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


async def stream_text_as_sse(text: str, model_used: str = "jarvis") -> AsyncGenerator[str, None]:
    """Async generator yielding SSE frames for a complete response string."""
    for idx, piece in enumerate(chunk_text(text)):
        yield format_sse_event({"index": idx, "delta": piece}, event="token")
    yield format_sse_event({"done": True, "model_used": model_used}, event="done")
