"""Offline Japanese-to-MoshiRAG-to-Japanese round-trip pipeline."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from .asr import ASRProvider
from .audio_format import convert_wav, silence, validate_wav, write_pcm16_wav
from .moshirag_folder_inference import MoshiRAGInferenceResult
from .translator import TranslationProvider
from .tts import TTSProvider


@dataclass(frozen=True)
class RoundTripPipelineResult:
    japanese_input_audio: Path
    japanese_transcript: str
    english_user_text: str
    english_input_audio: Path
    moshirag_english_audio: Path
    moshirag_english_transcript: str
    japanese_response_text: str
    japanese_output_audio: Path
    timings: dict[str, float] = field(default_factory=dict)
    artifacts: dict[str, Path] = field(default_factory=dict)


class MoshiRAGAudioProvider(Protocol):
    def run(self, input_audio_path: Path, output_directory: Path) -> MoshiRAGInferenceResult: ...


class MockMoshiRAGAudioProvider:
    response_text = "That sounds difficult. What tends to make the anxiety stronger at night?"

    def run(self, input_audio_path: Path, output_directory: Path) -> MoshiRAGInferenceResult:
        validate_wav(input_audio_path)
        output_directory = Path(output_directory)
        output_directory.mkdir(parents=True, exist_ok=True)
        output = output_directory / "moshirag_response_en.wav"
        write_pcm16_wav(output, silence(0.5, 24_000), 24_000)
        return MoshiRAGInferenceResult(
            input_audio_path=Path(input_audio_path),
            output_audio_path=output,
            output_json_path=None,
            command=["mock-moshirag"],
            return_code=0,
            elapsed_seconds=0.0,
            stdout="",
            stderr="",
        )


class JapaneseMoshiRAGRoundTripPipeline:
    def __init__(
        self,
        japanese_asr: ASRProvider,
        english_asr: ASRProvider,
        translator: TranslationProvider,
        english_tts: TTSProvider,
        japanese_tts: TTSProvider,
        moshirag: MoshiRAGAudioProvider,
        *,
        artifacts_directory: Path,
        moshirag_output_directory: Path | None = None,
        target_sample_rate: int = 24_000,
    ):
        self.japanese_asr = japanese_asr
        self.english_asr = english_asr
        self.translator = translator
        self.english_tts = english_tts
        self.japanese_tts = japanese_tts
        self.moshirag = moshirag
        self.artifacts_directory = Path(artifacts_directory)
        self.moshirag_output_directory = (
            Path(moshirag_output_directory)
            if moshirag_output_directory is not None
            else self.artifacts_directory / "moshirag"
        )
        self.target_sample_rate = target_sample_rate

    def run(self, japanese_input_audio: Path, japanese_output_audio: Path) -> RoundTripPipelineResult:
        started = time.perf_counter()
        validate_wav(japanese_input_audio)
        self.artifacts_directory.mkdir(parents=True, exist_ok=True)
        timings: dict[str, float] = {}

        transcript, timings["japanese_asr_seconds"] = self._timed(
            lambda: self.japanese_asr.transcribe(Path(japanese_input_audio), language="ja")
        )
        en_translation, timings["ja_to_en_translation_seconds"] = self._timed(
            lambda: self.translator.translate(transcript.text, "ja", "en")
        )
        raw_en = self.artifacts_directory / "user_input_en_raw.wav"
        _, timings["english_tts_seconds"] = self._timed(
            lambda: self.english_tts.synthesize(en_translation.translated_text, raw_en, language="en")
        )
        english_input = self.artifacts_directory / "user_input_en.wav"
        convert_wav(raw_en, english_input, target_sample_rate=self.target_sample_rate)
        inference, timings["moshirag_seconds"] = self._timed(
            lambda: self.moshirag.run(english_input, self.moshirag_output_directory)
        )
        validate_wav(inference.output_audio_path)
        response_transcript, timings["english_asr_seconds"] = self._timed(
            lambda: self.english_asr.transcribe(inference.output_audio_path, language="en")
        )
        ja_translation, timings["en_to_ja_translation_seconds"] = self._timed(
            lambda: self.translator.translate(response_transcript.text, "en", "ja")
        )
        raw_ja = self.artifacts_directory / "response_ja_raw.wav"
        _, timings["japanese_tts_seconds"] = self._timed(
            lambda: self.japanese_tts.synthesize(ja_translation.translated_text, raw_ja, language="ja")
        )
        japanese_output_audio = Path(japanese_output_audio)
        convert_wav(raw_ja, japanese_output_audio, target_sample_rate=self.target_sample_rate)
        info = validate_wav(japanese_output_audio)
        if info.sample_rate != self.target_sample_rate or info.channels != 1 or info.sample_width != 2:
            raise RuntimeError("Final Japanese WAV is not 24 kHz mono PCM16")
        timings["total_seconds"] = time.perf_counter() - started
        artifacts = {
            "english_input_audio": english_input,
            "moshirag_english_audio": inference.output_audio_path,
            "japanese_output_audio": japanese_output_audio,
        }
        if inference.output_json_path:
            artifacts["moshirag_json"] = inference.output_json_path
        return RoundTripPipelineResult(
            japanese_input_audio=Path(japanese_input_audio),
            japanese_transcript=transcript.text,
            english_user_text=en_translation.translated_text,
            english_input_audio=english_input,
            moshirag_english_audio=inference.output_audio_path,
            moshirag_english_transcript=response_transcript.text,
            japanese_response_text=ja_translation.translated_text,
            japanese_output_audio=japanese_output_audio,
            timings=timings,
            artifacts=artifacts,
        )

    @staticmethod
    def _timed(call):
        started = time.perf_counter()
        return call(), time.perf_counter() - started
