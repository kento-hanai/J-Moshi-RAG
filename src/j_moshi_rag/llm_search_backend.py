"""LLM-based retrieval backend with mock-first providers."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional, Protocol, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ConversationTurn = Mapping[str, str]


@dataclass(frozen=True)
class LLMReference:
    """A reference item returned by LLM search."""

    title: str
    content: str
    source: str = "llm_search"
    score: float = 1.0

    def to_dict(self) -> dict[str, object]:
        return {
            "title": self.title,
            "content": self.content,
            "source": self.source,
            "score": self.score,
        }


@dataclass(frozen=True)
class LLMSearchRequest:
    """Conversation context passed from MoshiRAG/J-Moshi into LLM search."""

    session_id: str
    turn_index: int
    conversation: Sequence[ConversationTurn]

    @classmethod
    def from_user_text(
        cls,
        user_text: str,
        *,
        session_id: str = "default",
        turn_index: int = 1,
    ) -> "LLMSearchRequest":
        return cls(
            session_id=session_id,
            turn_index=turn_index,
            conversation=[{"role": "user", "content": user_text}],
        )


@dataclass(frozen=True)
class LLMSearchResult:
    """Search decision, generated query, and reference text."""

    should_retrieve: bool
    query: str
    references: tuple[LLMReference, ...] = field(default_factory=tuple)
    reference_text: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "should_retrieve": self.should_retrieve,
            "query": self.query,
            "references": [reference.to_dict() for reference in self.references],
            "reference_text": self.reference_text,
        }


class LLMSearchProvider(Protocol):
    """Provider boundary for mock/Gemini/OpenAI search generation."""

    def search(self, request: LLMSearchRequest) -> LLMSearchResult:
        """Return a search result for the conversation context."""


class MockLLMSearchProvider:
    """Deterministic provider for tests, CI, and local demos."""

    def search(self, request: LLMSearchRequest) -> LLMSearchResult:
        user_text = _latest_user_text(request.conversation)
        query = _mock_query(user_text)
        reference_text = _mock_reference_text(user_text)
        reference = LLMReference(
            title="LLM-generated counseling reference",
            content=reference_text,
            source="llm_search",
            score=1.0,
        )
        return LLMSearchResult(
            should_retrieve=True,
            query=query,
            references=(reference,),
            reference_text=reference_text,
        )


class GeminiLLMSearchProvider:
    """Optional Gemini provider placeholder.

    The API key is read from the environment. Real API calls are intentionally
    not performed unless this class is extended by the user.
    """

    def __init__(self, api_key_env: str = "GOOGLE_API_KEY") -> None:
        self.api_key_env = api_key_env
        self.api_key = os.environ.get(api_key_env)

    def search(self, request: LLMSearchRequest) -> LLMSearchResult:
        if not self.api_key:
            raise RuntimeError(f"{self.api_key_env} is required for Gemini search.")
        raise NotImplementedError("GeminiLLMSearchProvider is optional and experimental.")


class OpenAILLMSearchProvider:
    """Generate a MoshiRAG reference with an OpenAI-compatible chat API."""

    def __init__(
        self,
        api_key_env: str = "OPENAI_API_KEY",
        *,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = 20.0,
        transport: Optional[
            Callable[
                [str, Mapping[str, str], Mapping[str, object], float],
                Mapping[str, object],
            ]
        ] = None,
    ) -> None:
        self.api_key_env = api_key_env
        self.api_key = os.environ.get(api_key_env)
        self.base_url = (
            base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"
        ).rstrip("/")
        self.model = model or os.environ.get("OPENAI_MODEL") or "gpt-4o-mini"
        self.timeout = timeout
        self._transport = transport or _post_json

    def search(self, request: LLMSearchRequest) -> LLMSearchResult:
        if not self.api_key:
            raise RuntimeError(f"{self.api_key_env} is required for OpenAI search.")
        conversation = _format_conversation(request.conversation)
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": MOSHIRAG_REFERENCE_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"次の会話に対する参照文を作成してください。\n\n{conversation}",
                },
            ],
            "temperature": 0.2,
            "max_tokens": 300,
        }
        response = self._transport(
            f"{self.base_url}/chat/completions",
            {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            payload,
            self.timeout,
        )
        reference_text = _chat_completion_text(response)
        if not reference_text:
            raise RuntimeError("OpenAI search returned an empty reference text.")
        reference = LLMReference(
            title="LLM-generated MoshiRAG reference",
            content=reference_text,
            source=f"openai:{self.model}",
            score=1.0,
        )
        return LLMSearchResult(
            should_retrieve=True,
            query=_latest_user_text(request.conversation),
            references=(reference,),
            reference_text=reference_text,
        )


MOSHIRAG_REFERENCE_SYSTEM_PROMPT = (
    "あなたは音声対話モデルを補助する参照文生成器です。会話履歴を読み、次の応答で役立つ"
    "事実、推論、応答方針を日本語で簡潔にまとめてください。話者への直接の呼びかけや前置きは避け、"
    "参照文だけを一段落で返してください。根拠のない断定はせず、情報不足なら確認すべき点を示してください。"
)


class LLMSearchBackend:
    """Retrieval backend that turns conversation context into reference text."""

    def __init__(
        self,
        provider: Optional[LLMSearchProvider] = None,
        *,
        max_reference_chars: int = 600,
        retrieve_after_turn: int = 1,
    ) -> None:
        self.provider = provider or MockLLMSearchProvider()
        self.max_reference_chars = max_reference_chars
        self.retrieve_after_turn = retrieve_after_turn

    @classmethod
    def from_provider_name(
        cls,
        provider_name: str,
        *,
        max_reference_chars: int = 600,
        retrieve_after_turn: int = 1,
    ) -> "LLMSearchBackend":
        return cls(
            provider=_make_provider(provider_name),
            max_reference_chars=max_reference_chars,
            retrieve_after_turn=retrieve_after_turn,
        )

    def search(self, request: LLMSearchRequest) -> LLMSearchResult:
        if request.turn_index < self.retrieve_after_turn:
            return LLMSearchResult(
                should_retrieve=False,
                query="",
                references=(),
                reference_text="",
            )
        result = self.provider.search(request)
        reference_text = _truncate(result.reference_text, self.max_reference_chars)
        references = tuple(
            LLMReference(
                title=reference.title,
                content=_truncate(reference.content, self.max_reference_chars),
                source=reference.source,
                score=reference.score,
            )
            for reference in result.references
        )
        return LLMSearchResult(
            should_retrieve=result.should_retrieve,
            query=result.query,
            references=references,
            reference_text=reference_text,
        )


def _make_provider(provider_name: str) -> LLMSearchProvider:
    normalized = provider_name.lower()
    if normalized == "mock":
        return MockLLMSearchProvider()
    if normalized == "gemini":
        return GeminiLLMSearchProvider()
    if normalized == "openai":
        return OpenAILLMSearchProvider()
    raise ValueError(f"Unsupported LLM search provider: {provider_name}")


def _latest_user_text(conversation: Sequence[ConversationTurn]) -> str:
    for turn in reversed(conversation):
        if turn.get("role") == "user":
            return turn.get("content", "")
    return conversation[-1].get("content", "") if conversation else ""


def _mock_query(user_text: str) -> str:
    if "発表" in user_text:
        return "発表前 不安 反すう思考 対処"
    if "眠" in user_text or "不安" in user_text:
        return "不安 睡眠 反すう思考 対処"
    return f"{user_text} カウンセリング 参考"


def _mock_reference_text(user_text: str) -> str:
    if "発表" in user_text:
        return (
            "ユーザーは発表前の不安と反すう思考に悩んでいる。まず共感し、"
            "すぐに解決策を押し付けず、不安が強くなる具体的な場面を1つ尋ねる。"
            "必要に応じてIf-Thenプランニングにつなげる。"
        )
    if "眠" in user_text or "不安" in user_text:
        return (
            "ユーザーは不安で眠れない状態。まず共感し、解決策を急がず、"
            "不安が強くなる場面を1つ尋ねる。必要なら寝る前に考えを書き出すなど、"
            "負担の小さい対処につなげる。"
        )
    return (
        "ユーザーの発話を受け止め、背景を急いで決めつけず、"
        "今いちばん困っている場面を1つ尋ねる。"
    )


def _truncate(text: str, max_chars: int) -> str:
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip()


def _format_conversation(conversation: Sequence[ConversationTurn]) -> str:
    role_names = {"user": "user", "assistant": "moshi", "system": "system"}
    lines = []
    for turn in conversation:
        content = str(turn.get("content", "")).strip()
        if content:
            lines.append(f"{role_names.get(turn.get('role', ''), 'user')}: {content}")
    return "\n".join(lines)


def _post_json(
    url: str,
    headers: Mapping[str, str],
    payload: Mapping[str, object],
    timeout: float,
) -> Mapping[str, object]:
    request = Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=dict(headers),
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI search HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"OpenAI search connection failed: {exc.reason}") from exc
    if not isinstance(data, Mapping):
        raise RuntimeError("OpenAI search returned an invalid JSON object.")
    return data


def _chat_completion_text(response: Mapping[str, object]) -> str:
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices:
        raise RuntimeError("OpenAI search response has no choices.")
    first = choices[0]
    if not isinstance(first, Mapping):
        raise RuntimeError("OpenAI search response choice is invalid.")
    message = first.get("message")
    if not isinstance(message, Mapping):
        raise RuntimeError("OpenAI search response has no message.")
    content = message.get("content")
    return content.strip() if isinstance(content, str) else ""
