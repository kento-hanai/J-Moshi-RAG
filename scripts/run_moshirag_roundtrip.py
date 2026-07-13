"""Run one offline Japanese audio round trip through MoshiRAG."""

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
    JapaneseMoshiRAGRoundTripPipeline,
    LLMTranslationProvider,
    MockASRProvider,
    MockMoshiRAGAudioProvider,
    MockTTSProvider,
    MockTranslationProvider,
    MoshiRAGFolderInference,
    OpenAICompatibleTTSProvider,
    SystemTTSProvider,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Offline Japanese MoshiRAG audio round trip")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--artifacts-dir", type=Path, default=Path("artifacts/roundtrip"))
    parser.add_argument("--asr-provider", choices=["mock", "faster-whisper"], default="mock")
    parser.add_argument("--asr-model", default="small")
    parser.add_argument("--asr-device", default="cpu")
    parser.add_argument("--asr-compute-type", default="int8")
    parser.add_argument("--translation-provider", choices=["mock", "llm"], default="mock")
    parser.add_argument("--translation-base-url", default=os.getenv("TRANSLATION_BASE_URL", ""))
    parser.add_argument("--translation-model", default=os.getenv("TRANSLATION_MODEL", ""))
    parser.add_argument("--translation-api-key-env", default="TRANSLATION_API_KEY")
    parser.add_argument("--translation-timeout", type=float, default=60.0)
    parser.add_argument("--tts-provider", choices=["mock", "system", "openai-compatible"], default="mock")
    parser.add_argument("--tts-base-url", default=os.getenv("TTS_BASE_URL", ""))
    parser.add_argument("--tts-model", default=os.getenv("TTS_MODEL", ""))
    parser.add_argument("--tts-api-key-env", default="TTS_API_KEY")
    parser.add_argument("--tts-english-voice", default=os.getenv("TTS_ENGLISH_VOICE", "alloy"))
    parser.add_argument("--tts-japanese-voice", default=os.getenv("TTS_JAPANESE_VOICE", "alloy"))
    parser.add_argument("--tts-speed", type=float, default=1.0)
    parser.add_argument("--moshirag-provider", choices=["mock", "real"], default="mock")
    parser.add_argument("--moshirag-root", type=Path, default=Path("third_party/moshi-rag"))
    parser.add_argument("--moshirag-python", default=sys.executable)
    parser.add_argument("--moshirag-output-dir", type=Path, default=Path("artifacts/roundtrip/moshirag"))
    parser.add_argument("--moshirag-timeout", type=float, default=600.0)
    parser.add_argument("--moshirag-hf-repo", default="")
    parser.add_argument("--moshirag-device", default="cuda:0")
    parser.add_argument("--keep-intermediate", action="store_true")
    parser.add_argument("--show-transcripts", action="store_true")
    parser.add_argument("--execute-real", action="store_true")
    parser.add_argument("--confirm-model-download", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser


def _require_env(name: str) -> str:
    value = os.getenv(name, "")
    if not value:
        raise RuntimeError(f"Environment variable {name} is required")
    return value


def build_pipeline(args: argparse.Namespace) -> JapaneseMoshiRAGRoundTripPipeline:
    if args.asr_provider == "mock":
        japanese_asr = MockASRProvider("最近、不安で眠れません")
        english_asr = MockASRProvider(MockMoshiRAGAudioProvider.response_text)
    else:
        japanese_asr = FasterWhisperASRProvider(
            args.asr_model, device=args.asr_device, compute_type=args.asr_compute_type
        )
        english_asr = FasterWhisperASRProvider(
            args.asr_model, device=args.asr_device, compute_type=args.asr_compute_type
        )

    if args.translation_provider == "mock":
        translator = MockTranslationProvider()
    else:
        translator = LLMTranslationProvider(
            args.translation_base_url,
            _require_env(args.translation_api_key_env),
            args.translation_model,
            timeout=args.translation_timeout,
        )

    if args.tts_provider == "mock":
        english_tts = japanese_tts = MockTTSProvider(sample_rate=24_000)
    elif args.tts_provider == "system":
        english_tts = SystemTTSProvider(voice=args.tts_english_voice)
        japanese_tts = SystemTTSProvider(voice=args.tts_japanese_voice)
    else:
        tts_key = _require_env(args.tts_api_key_env)
        english_tts = japanese_tts = OpenAICompatibleTTSProvider(
            args.tts_base_url,
            tts_key,
            args.tts_model,
            english_voice=args.tts_english_voice,
            japanese_voice=args.tts_japanese_voice,
            speed=args.tts_speed,
        )

    if args.moshirag_provider == "mock":
        moshirag = MockMoshiRAGAudioProvider()
    else:
        extra_args = ["--device", args.moshirag_device]
        if args.moshirag_hf_repo:
            extra_args.extend(["--hf-repo", args.moshirag_hf_repo])
        moshirag = MoshiRAGFolderInference(
            args.moshirag_root,
            python_executable=args.moshirag_python,
            timeout_seconds=args.moshirag_timeout,
            keep_intermediate=args.keep_intermediate,
            execute_real=args.execute_real,
            extra_args=extra_args,
        )
    return JapaneseMoshiRAGRoundTripPipeline(
        japanese_asr,
        english_asr,
        translator,
        english_tts,
        japanese_tts,
        moshirag,
        artifacts_directory=args.artifacts_dir,
        moshirag_output_directory=args.moshirag_output_dir,
    )


def _is_real(args: argparse.Namespace) -> bool:
    return any(
        value != "mock"
        for value in (args.asr_provider, args.translation_provider, args.tts_provider, args.moshirag_provider)
    )


def print_plan(args: argparse.Namespace) -> None:
    print("[Offline Round Trip Plan]")
    print(f"Input Japanese WAV: {args.input}")
    print(f"English input WAV: {args.artifacts_dir / 'user_input_en.wav'}")
    print(f"MoshiRAG input folder: temporary directory under {args.moshirag_output_dir}")
    print(
        "MoshiRAG command: "
        f"{args.moshirag_python} -m moshi.run_inference --input-dir <input-dir> "
        f"--output-dir <output-dir> --max-consecutive-silence-frames 40"
    )
    print(f"MoshiRAG response WAV: {args.moshirag_output_dir / 'moshirag_response_en.wav'}")
    print(f"Final Japanese WAV: {args.output}")
    print(
        "Providers: "
        f"ASR={args.asr_provider}, translation={args.translation_provider}, "
        f"TTS={args.tts_provider}, MoshiRAG={args.moshirag_provider}"
    )
    print("Required API settings: TRANSLATION_BASE_URL/API_KEY/MODEL and TTS_BASE_URL/API_KEY/MODEL")
    print("This dry-run does not load models, call APIs, or run MoshiRAG.")


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    if args.dry_run:
        print_plan(args)
        return 0
    if _is_real(args) and not args.execute_real:
        raise RuntimeError("Real providers require --execute-real")
    if args.moshirag_provider == "real" and not args.confirm_model_download:
        raise RuntimeError("Real MoshiRAG requires --confirm-model-download")
    if args.translation_provider == "llm" and (not args.translation_base_url or not args.translation_model):
        raise RuntimeError("Real translation requires TRANSLATION_BASE_URL and TRANSLATION_MODEL")
    if args.tts_provider == "openai-compatible" and (not args.tts_base_url or not args.tts_model):
        raise RuntimeError("Real TTS requires TTS_BASE_URL and TTS_MODEL")

    result = build_pipeline(args).run(args.input, args.output)
    print("[Round Trip Completed]")
    print(f"Japanese response WAV: {result.japanese_output_audio}")
    print(f"Total: {result.timings['total_seconds']:.3f}s")
    if args.show_transcripts:
        print("\n[Japanese Transcript]")
        print(result.japanese_transcript)
        print("\n[English User Text]")
        print(result.english_user_text)
        print("\n[MoshiRAG English Transcript]")
        print(result.moshirag_english_transcript)
        print("\n[Japanese Response]")
        print(result.japanese_response_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
