"""End-to-end mockable J-Moshi + Moshi-RAG pipeline."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping, Optional, Protocol, Sequence

from .j_moshi_adapter import MockJMoshiAdapter
from .llm_search_backend import LLMSearchBackend, LLMSearchRequest
from .reference_context import ReferenceContext, SourceDocument
from .retriever import RetrievalResult, Retriever


class Generator(Protocol):
    """Interface expected from a J-Moshi model wrapper."""

    def generate(self, prompt: str) -> str:
        """Generate an answer from a reference-injected prompt."""


@dataclass(frozen=True)
class GenerationResult:
    """Pipeline response with answer and retrieval provenance."""

    answer: str
    prompt: str
    references: tuple[SourceDocument, ...]


class MockJMoshiGenerator:
    """Deterministic generator used before loading the real J-Moshi model."""

    def generate(self, prompt: str) -> str:
        query = _extract_section(prompt, "質問", "参考情報")
        reference = _extract_reference_text(prompt)
        if not reference:
            return (
                "[mock-j-moshi]\n"
                f"「{query}」について、現時点では参考情報が見つかりませんでした。"
            )
        return (
            "[mock-j-moshi]\n"
            f"「{query}」については、参考情報では次のように説明されています。"
            f"{reference}"
        )


class JMoshiRAGPipeline:
    """Connect Moshi-RAG style retrieval to a J-Moshi style generator."""

    def __init__(self, retriever: Retriever, generator: Generator) -> None:
        self._retriever = retriever
        self._generator = generator

    def run(self, query: str, *, top_k: int = 3) -> GenerationResult:
        results = self._retriever.retrieve(query, top_k=top_k)
        context = ReferenceContext.from_results(results)
        prompt = context.as_generator_input(query)
        answer = self._generator.generate(prompt)
        return GenerationResult(answer=answer, prompt=prompt, references=context.sources)


class ConfigurableRAGPipeline:
    """Switch between local mock retrieval and LLM-search retrieval."""

    def __init__(
        self,
        *,
        backend: str,
        retriever: Optional[Retriever] = None,
        generator: Optional[Generator] = None,
        llm_search_backend: Optional[LLMSearchBackend] = None,
        j_moshi_adapter: Optional[MockJMoshiAdapter] = None,
    ) -> None:
        self.backend = backend
        self.retriever = retriever
        self.generator = generator or MockJMoshiGenerator()
        self.llm_search_backend = llm_search_backend or LLMSearchBackend()
        self.j_moshi_adapter = j_moshi_adapter or MockJMoshiAdapter()

    def run(
        self,
        query: str,
        *,
        conversation: Optional[Sequence[Mapping[str, str]]] = None,
        session_id: str = "default",
        turn_index: int = 1,
        top_k: int = 3,
    ) -> GenerationResult:
        if self.backend == "mock":
            if self.retriever is None:
                raise ValueError("retriever is required when backend='mock'.")
            return JMoshiRAGPipeline(self.retriever, self.generator).run(query, top_k=top_k)
        if self.backend != "llm_search":
            raise ValueError(f"Unsupported RAG backend: {self.backend}")

        request = LLMSearchRequest(
            session_id=session_id,
            turn_index=turn_index,
            conversation=conversation or [{"role": "user", "content": query}],
        )
        search_result = self.llm_search_backend.search(request)
        retrieval_results = [
            RetrievalResult(
                text=reference.content,
                source_id=reference.source,
                score=reference.score,
                metadata={"title": reference.title},
            )
            for reference in search_result.references
        ]
        context = ReferenceContext.from_results(retrieval_results)
        prompt = context.as_generator_input(query)
        answer = self.j_moshi_adapter.generate(
            user_text=query,
            reference_text=search_result.reference_text,
        )
        return GenerationResult(answer=answer, prompt=prompt, references=context.sources)


def _extract_section(prompt: str, start_label: str, end_label: str) -> str:
    pattern = rf"{re.escape(start_label)}:\n(?P<value>.*?)(?:\n\n{re.escape(end_label)}:|\Z)"
    match = re.search(pattern, prompt, flags=re.DOTALL)
    if not match:
        return ""
    return match.group("value").strip()


def _extract_reference_text(prompt: str) -> str:
    reference_block = _extract_section(prompt, "参考情報", "__END__")
    if reference_block == "(参考情報なし)":
        return ""
    lines = [
        line.strip()
        for line in reference_block.splitlines()
        if line.strip() and not line.startswith("[")
    ]
    return lines[0] if lines else ""
