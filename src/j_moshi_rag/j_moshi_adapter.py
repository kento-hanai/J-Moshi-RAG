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
        if "完璧" in reference_text or "スモールステップ" in reference_text:
            return (
                "完璧にできないと始めづらくなるんですね。参考文献では、"
                "最初から全部やろうとせず、「1分だけ」「一部だけ」のように"
                "行動のハードルを下げることが助けになるとされています。"
                "今できそうな一番小さい一歩は何になりそうですか？"
            )
        if "COM-B" in reference_text or "能力、機会、動機" in reference_text:
            return (
                "行動したい気持ちはあるのに進みにくい状態なんですね。参考文献では、"
                "行動の壁を能力・機会・動機に分けて整理します。今の難しさは、"
                "やり方、環境、気持ちのどれに一番近そうですか？"
            )
        if "選択肢" in reference_text or "先送り" in reference_text:
            return (
                "迷いが大きい時は、選択肢が多すぎること自体が負担になる場合があります。"
                "参考文献を踏まえると、まず候補を3つ以下に絞るのがよさそうです。"
                "今迷っている選択肢を一緒に少なくしてみますか？"
            )
        if "反すう" in reference_text or "脱中心化" in reference_text or "マインドフルネス" in reference_text:
            return (
                "同じ考えが何度も浮かぶと、とても疲れますよね。参考文献では、"
                "思考を消そうとするより、「今そういう考えが浮かんでいる」と"
                "少し距離を取って眺める練習が役立つとされています。"
                "今浮かんでいる考えを一言で表すと何ですか？"
            )
        if "If-Then" in reference_text or "もし" in reference_text:
            return (
                "不安になる場面を前もって決めておくと、次の行動を取りやすくなります。"
                "参考文献では「もしXが起きたらYをする」という形で小さな計画を"
                "作る方法が示されています。まず、どんな場面をXにしますか？"
            )
        if "眠" in user_text or "不安" in user_text:
            return (
                "眠れないくらい不安が続いているんですね。いきなり解決しようとしなくて"
                "大丈夫です。参考情報では、寝る前に悩みを書き出したり、呼吸を"
                "ゆっくり整えたりすると気持ちを落ち着けやすいとされています。"
                "まずは、どんな場面で一番不安が強くなりますか？"
            )
        return (
            "話してくれてありがとうございます。参考情報を踏まえると、まずは状況を"
            "一緒に整理するのがよさそうです。参考になりそうな点は次の内容です。"
            f"{_compact_reference(reference_text)} 今いちばん気になっていることは何ですか？"
        )


def _compact_reference(reference_text: str, *, limit: int = 120) -> str:
    text = " ".join(line.strip() for line in reference_text.splitlines() if line.strip())
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "..."


class RealJMoshiAdapter:
    """Optional experimental adapter for real J-Moshi loading."""

    def __init__(self, repo_id: str, *, hf_token: Optional[str] = None) -> None:
        self.repo_id = repo_id
        self.hf_token = hf_token

    def generate(self, *, user_text: str, reference_text: str) -> str:
        raise NotImplementedError(
            "Real J-Moshi loading is experimental and intentionally disabled in tests."
        )


def build_reference_system_prompt(*, user_text: str, reference_text: str) -> str:
    """Build the text fallback when model-internal reference injection is unavailable."""

    reference = reference_text.strip() or "利用できる参照情報はありません。"
    return (
        "あなたは日本語の音声対話アシスタントです。次の参照情報を内部知識として使い、"
        "自然で短い日本語で応答してください。参照情報をそのまま読み上げず、質問に関係する"
        "部分だけを使ってください。\n\n"
        f"ユーザー発話:\n{user_text.strip()}\n\n"
        f"参照情報:\n{reference}\n\n"
        "応答:"
    )
