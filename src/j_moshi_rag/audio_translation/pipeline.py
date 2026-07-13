"""Japanese WAV to English MoshiRAG-input WAV pipeline."""

from __future__ import annotations

import time
from pathlib import Path

from .asr import ASRProvider
from .audio_format import convert_wav, validate_wav
from .models import AudioInput, PipelineResult, SynthesisResult
from .translator import TranslationProvider
from .tts import TTSProvider


class JapaneseToEnglishAudioPipeline:
    def __init__(
        self,
        asr: ASRProvider,
        translator: TranslationProvider,
        tts: TTSProvider,
        *,
        target_sample_rate: int = 24_000,
    ):
        self.asr = asr
        self.translator = translator
        self.tts = tts
        self.target_sample_rate = target_sample_rate

    def run(self, input_audio_path: Path, output_audio_path: Path) -> PipelineResult:
        started = time.perf_counter()
        input_info = validate_wav(input_audio_path)
        input_audio = AudioInput(
            path=Path(input_audio_path),
            sample_rate=input_info.sample_rate,
            channels=input_info.channels,
            language="ja",
            duration_seconds=input_info.duration_seconds,
        )

        stage = time.perf_counter()
        transcription = self.asr.transcribe(Path(input_audio_path), language="ja")
        asr_seconds = time.perf_counter() - stage

        stage = time.perf_counter()
        if transcription.language == "en":
            translation = self.translator.translate(transcription.text, "en", "en")
        else:
            translation = self.translator.translate(transcription.text, "ja", "en")
        translation_seconds = time.perf_counter() - stage

        output_audio_path = Path(output_audio_path)
        raw_output = output_audio_path.with_name(output_audio_path.stem + ".raw.wav")
        stage = time.perf_counter()
        raw_synthesis = self.tts.synthesize(
            translation.translated_text,
            raw_output,
            language="en",
        )
        convert_wav(raw_output, output_audio_path, target_sample_rate=self.target_sample_rate)
        if raw_output != output_audio_path:
            raw_output.unlink(missing_ok=True)
        output_info = validate_wav(output_audio_path)
        synthesis = SynthesisResult(
            text=raw_synthesis.text,
            output_path=output_audio_path,
            sample_rate=output_info.sample_rate,
            duration_seconds=output_info.duration_seconds,
            provider=raw_synthesis.provider,
        )
        tts_seconds = time.perf_counter() - stage
        total_seconds = time.perf_counter() - started
        return PipelineResult(
            input_audio=input_audio,
            transcription=transcription,
            translation=translation,
            synthesis=synthesis,
            timings={
                "asr_seconds": asr_seconds,
                "translation_seconds": translation_seconds,
                "tts_seconds": tts_seconds,
                "total_seconds": total_seconds,
            },
        )
