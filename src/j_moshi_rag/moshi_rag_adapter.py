"""Adapter between MoshiRAG retrieval calls and LLMSearchBackend."""

from __future__ import annotations

from collections.abc import Mapping as MappingABC
from dataclasses import dataclass
import time
from typing import Mapping, Optional, Sequence

from .llm_search_backend import LLMSearchBackend, LLMSearchRequest


@dataclass
class MoshiRAGAdapter:
    """Expose LLMSearchBackend in a MoshiRAG-compatible retrieval shape."""

    backend: LLMSearchBackend
    backend_name: str = "llm_search"
    provider_name: str = "mock"

    def retrieve(self, payload: Mapping[str, object]) -> dict[str, object]:
        conversation = _conversation_from_payload(payload)
        request = LLMSearchRequest(
            session_id=str(payload.get("session_id", "default")),
            turn_index=int(payload.get("turn_index", len(conversation) or 1)),
            conversation=conversation,
        )
        result = self.backend.search(request)
        return {
            "reference_text": result.reference_text,
            "references": [reference.to_dict() for reference in result.references],
        }

    def health(self) -> dict[str, str]:
        return {
            "status": "ok",
            "backend": self.backend_name,
            "provider": self.provider_name,
        }


@dataclass
class MoshiRAGChatCompletionsAdapter:
    """OpenAI-compatible reference LLM endpoint for real MoshiRAG.

    MoshiRAG's Rust and Python paths call an OpenAI-compatible
    `/chat/completions` endpoint for reference generation. This adapter lets
    `LLMSearchBackend` stand in for that reference LLM.
    """

    backend: LLMSearchBackend
    model_name: str = "j-moshi-rag-llm-search"

    def chat_completions(self, payload: Mapping[str, object]) -> dict[str, object]:
        conversation = _conversation_from_openai_payload(payload)
        request = LLMSearchRequest(
            session_id=str(payload.get("user", "moshi-rag")),
            turn_index=len(conversation) or 1,
            conversation=conversation,
        )
        result = self.backend.search(request)
        model = str(payload.get("model", self.model_name))
        return {
            "id": "chatcmpl-j-moshi-rag-mock",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": result.reference_text,
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            },
        }


def create_app(
    adapter: MoshiRAGAdapter,
    openai_adapter: Optional[MoshiRAGChatCompletionsAdapter] = None,
):
    """Create an optional FastAPI app for mock and real MoshiRAG adapters."""

    try:
        from fastapi import FastAPI
    except ImportError as exc:
        raise RuntimeError("FastAPI is required to run the HTTP adapter.") from exc

    app = FastAPI()

    @app.get("/health")
    def health() -> dict[str, str]:
        return adapter.health()

    @app.post("/retrieve")
    def retrieve(payload: dict[str, object]) -> dict[str, object]:
        return adapter.retrieve(payload)

    @app.post("/v1/chat/completions")
    def chat_completions_v1(payload: dict[str, object]) -> dict[str, object]:
        active = openai_adapter or MoshiRAGChatCompletionsAdapter(adapter.backend)
        return active.chat_completions(payload)

    @app.post("/chat/completions")
    def chat_completions(payload: dict[str, object]) -> dict[str, object]:
        active = openai_adapter or MoshiRAGChatCompletionsAdapter(adapter.backend)
        return active.chat_completions(payload)

    return app


def _conversation_from_payload(payload: Mapping[str, object]) -> Sequence[Mapping[str, str]]:
    raw_conversation = payload.get("conversation", [])
    if not isinstance(raw_conversation, list):
        return []
    conversation: list[Mapping[str, str]] = []
    for turn in raw_conversation:
        if not isinstance(turn, MappingABC):
            continue
        conversation.append(
            {
                "role": str(turn.get("role", "")),
                "content": str(turn.get("content", "")),
            }
        )
    return conversation


def _conversation_from_openai_payload(payload: Mapping[str, object]) -> Sequence[Mapping[str, str]]:
    raw_messages = payload.get("messages", [])
    if not isinstance(raw_messages, list):
        return []
    latest_user_content = ""
    for message in raw_messages:
        if not isinstance(message, MappingABC):
            continue
        if str(message.get("role", "")) != "user":
            continue
        latest_user_content = _message_content_to_text(message.get("content", ""))
    return _conversation_from_moshi_reference_prompt(latest_user_content)


def _message_content_to_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, MappingABC):
                text = item.get("text")
                if text:
                    parts.append(str(text))
            elif item:
                parts.append(str(item))
        return "\n".join(parts)
    return str(content)


def _conversation_from_moshi_reference_prompt(prompt_text: str) -> Sequence[Mapping[str, str]]:
    conversation: list[Mapping[str, str]] = []
    for raw_line in prompt_text.splitlines():
        line = raw_line.strip()
        if line.startswith("Human:"):
            conversation.append({"role": "user", "content": line.split("Human:", 1)[1].strip()})
        elif line.startswith("moshi:"):
            conversation.append(
                {"role": "assistant", "content": line.split("moshi:", 1)[1].strip()}
            )
    if conversation:
        return conversation
    return [{"role": "user", "content": prompt_text}]
