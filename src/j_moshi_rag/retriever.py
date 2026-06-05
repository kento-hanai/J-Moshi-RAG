"""Retrieval boundary for the J-Moshi + Moshi-RAG prototype."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from collections.abc import Mapping as MappingABC
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping, Optional, Protocol, Sequence, Union


@dataclass(frozen=True)
class RetrievalResult:
    """Text returned by retrieval with lightweight source metadata."""

    text: str
    source_id: str
    score: float = 0.0
    metadata: Mapping[str, str] = field(default_factory=dict)


class Retriever(Protocol):
    """Interface expected from Moshi-RAG retrieval adapters."""

    def retrieve(self, query: str, *, top_k: int = 3) -> Sequence[RetrievalResult]:
        """Return reference texts relevant to a Japanese query."""


class ReferenceTextBackend(Protocol):
    """Moshi-RAG compatible backend shape: query in, reference texts out."""

    def search(self, query: str, *, top_k: int = 3) -> list[str]:
        """Return Japanese reference texts for a user utterance."""


class InMemoryRetriever:
    """Small deterministic retriever for tests and local smoke runs."""

    def __init__(self, documents: Sequence[RetrievalResult]) -> None:
        self._documents = list(documents)

    def retrieve(self, query: str, *, top_k: int = 3) -> list[RetrievalResult]:
        ranked = sorted(
            self._documents,
            key=lambda document: (
                _hybrid_similarity(query, document.text),
                document.score,
            ),
            reverse=True,
        )
        return ranked[:top_k]

    def search(self, query: str, *, top_k: int = 3) -> list[str]:
        """Return only reference texts for Moshi-RAG style injection."""

        return [result.text for result in self.retrieve(query, top_k=top_k)]


class LocalJSONLRetriever:
    """Lightweight Japanese retriever backed by local JSONL documents.

    Each JSONL row should contain a reference text field named `text`,
    `reference`, or `content`. Optional `id`/`source_id` and `metadata` fields
    are preserved in `RetrievalResult`.
    """

    def __init__(self, jsonl_path: Union[str, Path]) -> None:
        self.jsonl_path = Path(jsonl_path)
        self._documents = self._load_documents(self.jsonl_path)

    def retrieve(self, query: str, *, top_k: int = 3) -> list[RetrievalResult]:
        scored = []
        for document in self._documents:
            score = _hybrid_similarity(query, document.text)
            if score > 0:
                scored.append((score, document))

        scored.sort(key=lambda item: (item[0], item[1].score), reverse=True)
        return [
            RetrievalResult(
                text=document.text,
                source_id=document.source_id,
                score=score,
                metadata=document.metadata,
            )
            for score, document in scored[:top_k]
        ]

    def search(self, query: str, *, top_k: int = 3) -> list[str]:
        """Return Japanese reference texts, matching Moshi-RAG backend usage."""

        return [result.text for result in self.retrieve(query, top_k=top_k)]

    @staticmethod
    def _load_documents(jsonl_path: Path) -> list[RetrievalResult]:
        documents: list[RetrievalResult] = []
        with jsonl_path.open(encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                text = _first_present(row, ("text", "reference", "content"))
                if not text:
                    continue
                source_id = str(
                    _first_present(row, ("source_id", "id", "doc_id"))
                    or f"{jsonl_path.name}:{line_number}"
                )
                metadata = row.get("metadata", {})
                if not isinstance(metadata, MappingABC):
                    metadata = {}
                documents.append(
                    RetrievalResult(
                        text=str(text),
                        source_id=source_id,
                        metadata={str(key): str(value) for key, value in metadata.items()},
                    )
                )
        return documents


def _first_present(row: Mapping[str, object], keys: Iterable[str]) -> Optional[object]:
    for key in keys:
        value = row.get(key)
        if value:
            return value
    return None


def _hybrid_similarity(query: str, text: str) -> float:
    query_tokens = _tokenize_ja(query)
    text_tokens = _tokenize_ja(text)
    if not query_tokens or not text_tokens:
        return 0.0

    lexical = _cosine_similarity(Counter(query_tokens), Counter(text_tokens))
    query_grams = set(_char_ngrams(query, n=2)) | set(_char_ngrams(query, n=3))
    text_grams = set(_char_ngrams(text, n=2)) | set(_char_ngrams(text, n=3))
    overlap = len(query_grams & text_grams) / len(query_grams) if query_grams else 0.0
    substring_bonus = 0.25 if any(token in text for token in query_tokens) else 0.0
    return lexical + overlap + substring_bonus


def _tokenize_ja(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text.lower())
    words = re.findall(r"[a-z0-9]+|[ぁ-んァ-ンー一-龥]+", normalized)
    tokens: list[str] = []
    for word in words:
        tokens.append(word)
        if re.search(r"[ぁ-んァ-ンー一-龥]", word):
            tokens.extend(_char_ngrams(word, n=2))
    return tokens


def _char_ngrams(text: str, *, n: int) -> list[str]:
    chars = [
        char
        for char in text.lower()
        if re.match(r"[a-z0-9ぁ-んァ-ンー一-龥]", char)
    ]
    if len(chars) < n:
        return ["".join(chars)] if chars else []
    return ["".join(chars[index : index + n]) for index in range(len(chars) - n + 1)]


def _cosine_similarity(left: Counter[str], right: Counter[str]) -> float:
    common = set(left) & set(right)
    numerator = sum(left[token] * right[token] for token in common)
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if not left_norm or not right_norm:
        return 0.0
    return numerator / (left_norm * right_norm)
