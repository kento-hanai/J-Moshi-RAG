"""Replaceable text translation adapters."""

from __future__ import annotations

import json
from typing import Protocol
from urllib.request import Request, urlopen

from .models import TranslationResult


class TranslationProvider(Protocol):
    def translate(
        self, text: str, source_language: str, target_language: str
    ) -> TranslationResult: ...


class MockTranslationProvider:
    _KNOWN = {
        ("ja", "en"): "I have been feeling anxious lately and cannot sleep.",
        ("en", "ja"): "最近、不安を感じていて眠れません。",
    }

    def translate(self, text: str, source_language: str, target_language: str) -> TranslationResult:
        if not text.strip():
            raise ValueError("Translation input must not be empty")
        translated = (
            text
            if source_language == target_language
            else self._KNOWN.get((source_language, target_language), f"[{target_language}] {text}")
        )
        return TranslationResult(
            source_text=text,
            translated_text=translated,
            source_language=source_language,
            target_language=target_language,
            provider="mock",
        )


class LLMTranslationProvider:
    """OpenAI-compatible translation provider with a dialogue-preserving prompt."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 60.0):
        if not api_key:
            raise ValueError("Translation API key is required")
        self.endpoint = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def translate(self, text: str, source_language: str, target_language: str) -> TranslationResult:
        if not text.strip():
            raise ValueError("Translation input must not be empty")
        payload = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 512,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Translate spoken dialogue faithfully. Preserve meaning, emotional "
                        "intensity, names, and factual details. Add or omit nothing. Do not turn "
                        "ordinary psychological expressions into diagnostic terms. Use natural "
                        "spoken language suitable for TTS. Return only the translation."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Translate from {source_language} to {target_language}:\n{text}",
                },
            ],
        }
        request = Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
            translated = result["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            raise RuntimeError(f"Translation API request failed: {exc}") from exc
        if not translated:
            raise RuntimeError("Translation API returned empty content")
        return TranslationResult(
            source_text=text,
            translated_text=translated,
            source_language=source_language,
            target_language=target_language,
            provider="llm-openai-compatible",
        )
