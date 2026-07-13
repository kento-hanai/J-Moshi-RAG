"""Small PCM WAV utilities that do not require ffmpeg or NumPy."""

from __future__ import annotations

import math
import struct
import wave
from dataclasses import dataclass
from pathlib import Path


class AudioFormatError(ValueError):
    """Raised when an audio file cannot be used by the MVP."""


@dataclass(frozen=True)
class WavInfo:
    path: Path
    sample_rate: int
    channels: int
    sample_width: int
    frame_count: int
    duration_seconds: float


def inspect_wav(path: Path) -> WavInfo:
    path = Path(path)
    if not path.is_file():
        raise AudioFormatError(f"WAV file does not exist: {path}")
    try:
        with wave.open(str(path), "rb") as wav:
            if wav.getcomptype() != "NONE":
                raise AudioFormatError("Only uncompressed PCM WAV is supported")
            sample_rate = wav.getframerate()
            channels = wav.getnchannels()
            sample_width = wav.getsampwidth()
            frame_count = wav.getnframes()
    except (wave.Error, EOFError, OSError) as exc:
        raise AudioFormatError(f"Invalid WAV file: {path}: {exc}") from exc
    if sample_rate <= 0 or channels <= 0 or frame_count <= 0:
        raise AudioFormatError("WAV must contain non-empty audio with a valid sample rate")
    if sample_width != 2:
        raise AudioFormatError("Only 16-bit PCM WAV is supported")
    return WavInfo(
        path=path,
        sample_rate=sample_rate,
        channels=channels,
        sample_width=sample_width,
        frame_count=frame_count,
        duration_seconds=frame_count / sample_rate,
    )


def validate_wav(path: Path, *, max_duration_seconds: float = 300.0) -> WavInfo:
    info = inspect_wav(path)
    if info.duration_seconds > max_duration_seconds:
        raise AudioFormatError(
            f"WAV duration {info.duration_seconds:.1f}s exceeds the {max_duration_seconds:.1f}s limit"
        )
    return info


def _decode_pcm16(frames: bytes, channels: int) -> list[float]:
    count = len(frames) // 2
    values = struct.unpack(f"<{count}h", frames)
    if channels == 1:
        return [value / 32768.0 for value in values]
    mono: list[float] = []
    for offset in range(0, len(values), channels):
        mono.append(sum(values[offset : offset + channels]) / (channels * 32768.0))
    return mono


def _resample(samples: list[float], source_rate: int, target_rate: int) -> list[float]:
    if source_rate == target_rate:
        return samples
    target_count = max(1, round(len(samples) * target_rate / source_rate))
    if len(samples) == 1:
        return samples * target_count
    scale = source_rate / target_rate
    output: list[float] = []
    for index in range(target_count):
        source_position = min(index * scale, len(samples) - 1)
        left = int(source_position)
        right = min(left + 1, len(samples) - 1)
        fraction = source_position - left
        output.append(samples[left] * (1.0 - fraction) + samples[right] * fraction)
    return output


def _normalize(samples: list[float], peak: float) -> list[float]:
    current_peak = max((abs(value) for value in samples), default=0.0)
    if current_peak == 0.0 or current_peak <= peak:
        return samples
    gain = peak / current_peak
    return [value * gain for value in samples]


def write_pcm16_wav(path: Path, samples: list[float], sample_rate: int) -> WavInfo:
    if not samples:
        raise AudioFormatError("Cannot write an empty WAV")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = b"".join(
        struct.pack("<h", max(-32768, min(32767, round(value * 32767.0)))) for value in samples
    )
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    return inspect_wav(path)


def convert_wav(
    input_path: Path,
    output_path: Path,
    *,
    target_sample_rate: int = 24_000,
    normalize_peak: float = 0.95,
) -> WavInfo:
    info = validate_wav(input_path)
    with wave.open(str(info.path), "rb") as wav:
        frames = wav.readframes(wav.getnframes())
    samples = _decode_pcm16(frames, info.channels)
    samples = _resample(samples, info.sample_rate, target_sample_rate)
    samples = _normalize(samples, normalize_peak)
    return write_pcm16_wav(output_path, samples, target_sample_rate)


def silence(duration_seconds: float, sample_rate: int) -> list[float]:
    if not math.isfinite(duration_seconds) or duration_seconds <= 0:
        raise ValueError("duration_seconds must be greater than zero")
    return [0.0] * max(1, round(duration_seconds * sample_rate))
