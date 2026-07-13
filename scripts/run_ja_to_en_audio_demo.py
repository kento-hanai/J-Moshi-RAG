"""Create a MoshiRAG-ready English WAV from a Japanese WAV."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from j_moshi_rag.audio_translation import (  # noqa: E402
    FasterWhisperASRProvider,
    JapaneseToEnglishAudioPipeline,
    LLMTranslationProvider,
    MockASRProvider,
    MockTTSProvider,
    MockTranslationProvider,
    SystemTTSProvider,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Japanese WAV to English MoshiRAG WAV MVP")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--asr-provider", choices=["mock", "whisper", "faster-whisper"], default="mock"
    )
    parser.add_argument("--translation-provider", choices=["mock", "llm"], default="mock")
    parser.add_argument("--tts-provider", choices=["mock", "system"], default="mock")
    parser.add_argument("--asr-model", default="small")
    parser.add_argument("--asr-device", default="cpu")
    parser.add_argument("--asr-compute-type", default="int8")
    parser.add_argument("--whisper-task", choices=["transcribe", "translate"], default="transcribe")
    parser.add_argument("--translation-base-url", default=os.getenv("TRANSLATION_BASE_URL", ""))
    parser.add_argument("--translation-model", default=os.getenv("TRANSLATION_MODEL", ""))
    parser.add_argument("--translation-api-key-env", default="TRANSLATION_API_KEY")
    parser.add_argument("--tts-voice", default="")
    parser.add_argument("--sample-rate", type=int, default=24_000)
    return parser


def build_pipeline(args: argparse.Namespace) -> JapaneseToEnglishAudioPipeline:
    if args.asr_provider == "mock":
        asr = MockASRProvider()
    else:
        asr = FasterWhisperASRProvider(
            args.asr_model,
            device=args.asr_device,
            compute_type=args.asr_compute_type,
            task=args.whisper_task,
        )
    if args.translation_provider == "mock":
        translator = MockTranslationProvider()
    else:
        api_key = os.getenv(args.translation_api_key_env, "")
        if not args.translation_base_url or not args.translation_model or not api_key:
            raise RuntimeError(
                "LLM translation requires --translation-base-url, --translation-model, "
                f"and environment variable {args.translation_api_key_env}"
            )
        translator = LLMTranslationProvider(
            args.translation_base_url,
            api_key,
            args.translation_model,
        )
    tts = (
        MockTTSProvider(sample_rate=args.sample_rate)
        if args.tts_provider == "mock"
        else SystemTTSProvider(sample_rate=args.sample_rate, voice=args.tts_voice)
    )
    return JapaneseToEnglishAudioPipeline(
        asr,
        translator,
        tts,
        target_sample_rate=args.sample_rate,
    )


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    result = build_pipeline(args).run(args.input, args.output)
    print("[Input Audio]")
    print(result.input_audio.path)
    print("\n[Japanese Transcript]")
    print(result.transcription.text)
    print("\n[English Translation]")
    print(result.translation.translated_text)
    print("\n[English Audio]")
    print(result.synthesis.output_path)
    print("\n[Timings]")
    print(f"ASR: {result.timings['asr_seconds']:.3f}s")
    print(f"Translation: {result.timings['translation_seconds']:.3f}s")
    print(f"TTS: {result.timings['tts_seconds']:.3f}s")
    print(f"Total: {result.timings['total_seconds']:.3f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
