"""Replaceable text translation adapters."""

from __future__ import annotations

import json
import time
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .models import TranslationResult


class TranslationProvider(Protocol):
    def translate(
        self, text: str, source_language: str, target_language: str
    ) -> TranslationResult: ...


class MockTranslationProvider:
    _KNOWN = {
        ("最近、不安で眠れません", "ja", "en"): "I have been feeling anxious lately and cannot sleep.",
        (
            "That sounds difficult. What tends to make the anxiety stronger at night?",
            "en",
            "ja",
        ): "それはつらいですね。夜に不安が強くなるのは、どのようなときですか。",
    }

    def translate(self, text: str, source_language: str, target_language: str) -> TranslationResult:
        if not text.strip():
            raise ValueError("Translation input must not be empty")
        translated = (
            text
            if source_language == target_language
            else self._KNOWN.get(
                (text, source_language, target_language), f"[{target_language}] {text}"
            )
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

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        retries: int = 2,
    ):
        if not api_key:
            raise ValueError("Translation API key is required")
        self.endpoint = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.retries = max(0, retries)

    def translate(self, text: str, source_language: str, target_language: str) -> TranslationResult:
        if not text.strip():
            raise ValueError("Translation input must not be empty")
        direction_note = (
            "For Japanese to English, use concise, easy-to-pronounce spoken English."
            if source_language == "ja" and target_language == "en"
            else "For English to Japanese, preserve facts, uncertainty, and the speaker's intent."
        )
        payload = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 512,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Translate spoken dialogue faithfully. Preserve meaning, emotional "
                        "intensity, names, subject, negation, uncertainty, and factual details. "
                        "Add or omit nothing. Do not answer a question or turn ordinary psychological "
                        "expressions into diagnostic terms. Use natural spoken language suitable for "
                        f"TTS. {direction_note} Return only the translation."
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
        result = self._post_with_retry(request)
        try:
            translated = result["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise RuntimeError("Translation API returned an unexpected response shape") from exc
        if not translated:
            raise RuntimeError("Translation API returned empty content")
        return TranslationResult(
            source_text=text,
            translated_text=translated,
            source_language=source_language,
            target_language=target_language,
            provider="llm-openai-compatible",
        )

    def _post_with_retry(self, request: Request) -> dict:
        for attempt in range(self.retries + 1):
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except HTTPError as exc:
                detail = exc.read(512).decode("utf-8", errors="replace")
                retryable = exc.code == 429 or exc.code >= 500
                if retryable and attempt < self.retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise RuntimeError(
                    f"Translation API HTTP {exc.code}: {detail or exc.reason}"
                ) from exc
            except (URLError, TimeoutError) as exc:
                if attempt < self.retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise RuntimeError(f"Translation API connection failed: {exc.reason if isinstance(exc, URLError) else exc}") from exc
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise RuntimeError("Translation API returned invalid JSON") from exc
        raise AssertionError("unreachable")
