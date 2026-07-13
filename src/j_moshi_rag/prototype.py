"""J-Moshi + local RAG reference prototype.

This module keeps the first working target simple: J-Moshi can stay as the
speech-facing process, while this prototype receives recognized Japanese text,
retrieves local references, and returns an answer text that can be spoken or
shown by the surrounding application.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

from .config import JMoshiRAGConfig, load_config
from .j_moshi_adapter import MockJMoshiAdapter
from .reference_context import ReferenceContext, SourceDocument
from .retriever import LocalJSONLRetriever, Retriever


RAG_INTENT_MIN_SCORE = 0.30
MIN_RAG_UTTERANCE_LENGTH = 4


@dataclass(frozen=True)
class JMoshiRAGResponse:
    """Result returned by the practical J-Moshi + RAG prototype."""

    user_text: str
    answer_text: str
    reference_text: str
    references: tuple[SourceDocument, ...]
    prompt: str

    def to_dict(self, *, include_prompt: bool = False) -> dict[str, object]:
        payload: dict[str, object] = {
            "user_text": self.user_text,
            "answer_text": self.answer_text,
            "reference_text": self.reference_text,
            "references": [
                {
                    "index": reference.index,
                    "source": reference.source_id,
                    "score": reference.score,
                    "text": reference.text,
                }
                for reference in self.references
            ],
        }
        if include_prompt:
            payload["prompt"] = self.prompt
        return payload


@dataclass(frozen=True)
class RAGUseDecision:
    """Lightweight decision about whether a user utterance needs RAG."""

    use_rag: bool
    reason: str
    score: float = 0.0

    def to_dict(self) -> dict[str, object]:
        return {
            "use_rag": self.use_rag,
            "reason": self.reason,
            "score": self.score,
        }


class JMoshiRAGPrototype:
    """Outer-loop RAG prototype for J-Moshi speech dialogue."""

    def __init__(
        self,
        retriever: Retriever,
        *,
        top_k: int = 2,
        j_moshi_adapter: Optional[MockJMoshiAdapter] = None,
    ) -> None:
        self.retriever = retriever
        self.top_k = top_k
        self.j_moshi_adapter = j_moshi_adapter or MockJMoshiAdapter()

    @classmethod
    def from_config(cls, config: JMoshiRAGConfig) -> "JMoshiRAGPrototype":
        retriever = LocalJSONLRetriever(config.retrieval.knowledge_path)
        return cls(retriever, top_k=config.retrieval.top_k)

    @classmethod
    def from_config_path(cls, config_path: str | Path) -> "JMoshiRAGPrototype":
        return cls.from_config(load_config(Path(config_path)))

    def respond(self, user_text: str, *, top_k: Optional[int] = None) -> JMoshiRAGResponse:
        results = self.retriever.retrieve(user_text, top_k=top_k or self.top_k)
        context = ReferenceContext.from_results(results)
        prompt = context.as_generator_input(user_text)
        reference_text = _join_reference_texts(context.sources)
        answer = self.j_moshi_adapter.generate(
            user_text=user_text,
            reference_text=reference_text,
        )
        return JMoshiRAGResponse(
            user_text=user_text,
            answer_text=answer,
            reference_text=reference_text,
            references=context.sources,
            prompt=prompt,
        )

    def should_use_rag(self, user_text: str, *, top_k: int = 1) -> RAGUseDecision:
        text = user_text.strip()
        if not text:
            return RAGUseDecision(False, "発話が空です。", 0.0)
        if _is_light_backchannel(text):
            return RAGUseDecision(False, "短い相槌や挨拶なので、J-Moshi側の自然な応答に任せます。", 0.0)
        if len(_normalize_for_decision(text)) < MIN_RAG_UTTERANCE_LENGTH:
            return RAGUseDecision(False, "発話が短いため、J-Moshi側の自然な応答に任せます。", 0.0)
        if _has_reference_intent(text):
            best_score = _best_retrieval_score(self.retriever.retrieve(text, top_k=top_k))
            if best_score >= RAG_INTENT_MIN_SCORE:
                return RAGUseDecision(True, "文献や根拠に基づく内容回答が必要そうです。", best_score)
            return RAGUseDecision(False, "相談意図はありますが、文献データベースとの一致が弱いためRAGを使いません。", best_score)

        best_score = _best_retrieval_score(self.retriever.retrieve(text, top_k=top_k))
        return RAGUseDecision(False, "明確な相談や文献参照の意図がないため、RAGを使いません。", best_score)


def _join_reference_texts(references: Sequence[SourceDocument]) -> str:
    return "\n".join(reference.text for reference in references if reference.text.strip())


def _best_retrieval_score(results: Sequence[object]) -> float:
    if not results:
        return 0.0
    score = getattr(results[0], "score", 0.0)
    try:
        return float(score)
    except (TypeError, ValueError):
        return 0.0


def _is_light_backchannel(text: str) -> bool:
    normalized = _normalize_for_decision(text)
    light_phrases = {
        "はい",
        "うん",
        "ええ",
        "そうですね",
        "そうなんですね",
        "なるほど",
        "ありがとう",
        "ありがとうございます",
        "こんにちは",
        "こんばんは",
        "おはよう",
        "大丈夫です",
        "よろしく",
        "よろしくお願いします",
        "よろしくお願いいたします",
        "お願いします",
    }
    return normalized in light_phrases


def _normalize_for_decision(text: str) -> str:
    normalized = text.strip().replace("。", "").replace("、", "").replace("！", "").replace("?", "")
    return normalized.replace("？", "").replace(" ", "").replace("　", "").lower()


def _has_reference_intent(text: str) -> bool:
    cues = (
        "不安",
        "眠れ",
        "つらい",
        "困って",
        "悩",
        "改善",
        "対策",
        "方法",
        "どうしたら",
        "なぜ",
        "理由",
        "教えて",
        "知りたい",
        "根拠",
        "文献",
        "研究",
        "論文",
        "効果",
        "比較",
        "選択",
        "比べ",
        "落ち込",
        "完璧",
        "始められ",
        "できない",
        "先延ばし",
        "行動",
        "習慣",
    )
    return any(cue in text for cue in cues)
