"""Adapters that isolate J-Moshi model boundaries from RAG orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class MockJMoshiAdapter:
    """Pretend J-Moshi can consume user text plus RAG reference text."""

    model_name: str = "mock-j-moshi"

    def generate(self, *, user_text: str, reference_text: str) -> str:
        if not reference_text:
            return (
                "話してくれてありがとうございます。今の状況をもう少し知りたいので、"
                "いちばんつらくなる場面を1つ教えてください。"
            )
        if "眠" in user_text or "不安" in user_text:
            return (
                "眠れないくらい不安が続いているんですね。いきなり解決しようとしなくて"
                "大丈夫です。どんな場面で一番不安が強くなりますか？"
            )
        return (
            "話してくれてありがとうございます。参考情報を踏まえると、まずは状況を"
            "一緒に整理するのがよさそうです。今いちばん気になっていることは何ですか？"
        )


class RealJMoshiAdapter:
    """Optional experimental adapter for real J-Moshi loading."""

    def __init__(self, repo_id: str, *, hf_token: Optional[str] = None) -> None:
        self.repo_id = repo_id
        self.hf_token = hf_token

    def generate(self, *, user_text: str, reference_text: str) -> str:
        raise NotImplementedError(
            "Real J-Moshi loading is experimental and intentionally disabled in tests."
        )
