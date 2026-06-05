"""Reference context formatting before handing text to generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .retriever import RetrievalResult


@dataclass(frozen=True)
class SourceDocument:
    """Normalized reference document injected into a generator prompt."""

    index: int
    text: str
    source_id: str
    score: float


@dataclass(frozen=True)
class ReferenceContext:
    """Formatted reference block plus normalized source objects."""

    text: str
    sources: tuple[SourceDocument, ...]

    @classmethod
    def from_results(cls, results: Sequence[RetrievalResult]) -> "ReferenceContext":
        sources = tuple(
            SourceDocument(
                index=index,
                text=result.text.strip(),
                source_id=result.source_id,
                score=result.score,
            )
            for index, result in enumerate(results, start=1)
            if result.text.strip()
        )
        lines = [
            f"[{source.index}] source={source.source_id} score={source.score:.3f}\n{source.text}"
            for source in sources
        ]
        return cls(text="\n\n".join(lines), sources=sources)

    def as_generator_input(self, query: str) -> str:
        """Build the reference-injected prompt shape sent to J-Moshi."""

        return (
            "以下の参考情報を使って、日本語で回答してください。\n\n"
            f"質問:\n{query}\n\n"
            f"参考情報:\n{self.text if self.text else '(参考情報なし)'}"
        )
