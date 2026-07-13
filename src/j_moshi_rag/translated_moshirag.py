"""Turn-based Japanese gateway around the English MoshiRAG audio server."""

from __future__ import annotations

import asyncio
import io
import json
import wave
from dataclasses import asdict, dataclass
from typing import Protocol
from urllib.request import Request, urlopen

import numpy as np


TARGET_SAMPLE_RATE = 24_000


class SpeechRecognizer(Protocol):
    def transcribe(self, pcm: np.ndarray, sample_rate: int) -> str: ...


class Translator(Protocol):
    def translate(self, text: str, source_language: str, target_language: str) -> str: ...


class SpeechSynthesizer(Protocol):
    def synthesize(self, text: str) -> tuple[np.ndarray, int]: ...


class MoshiAudioClient(Protocol):
    async def ask(self, pcm: np.ndarray, sample_rate: int) -> str: ...

    async def close(self) -> None: ...


@dataclass(frozen=True)
class TranslatedTurn:
    japanese_transcript: str
    english_query: str
    english_response: str
    japanese_response: str
    japanese_audio_wav: bytes

    def metadata(self) -> dict[str, str]:
        data = asdict(self)
        data.pop("japanese_audio_wav")
        return data


def decode_wav(data: bytes) -> tuple[np.ndarray, int]:
    with wave.open(io.BytesIO(data), "rb") as wav:
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
        sample_rate = wav.getframerate()
        frames = wav.readframes(wav.getnframes())
    if sample_width != 2:
        raise ValueError("Only 16-bit PCM WAV input is supported")
    pcm = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        pcm = pcm.reshape(-1, channels).mean(axis=1)
    return pcm, sample_rate


def encode_wav(pcm: np.ndarray, sample_rate: int) -> bytes:
    pcm16 = (np.clip(pcm, -1.0, 1.0) * 32767.0).astype("<i2")
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm16.tobytes())
    return output.getvalue()


def resample_audio(pcm: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    if source_rate == target_rate or pcm.size == 0:
        return pcm.astype(np.float32, copy=False)
    target_length = max(1, round(pcm.size * target_rate / source_rate))
    source_x = np.linspace(0.0, 1.0, pcm.size, endpoint=False)
    target_x = np.linspace(0.0, 1.0, target_length, endpoint=False)
    return np.interp(target_x, source_x, pcm).astype(np.float32)


class OpenAICompatibleTranslator:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 60.0):
        self.endpoint = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def translate(self, text: str, source_language: str, target_language: str) -> str:
        payload = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 512,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You translate spoken dialogue faithfully. Preserve meaning, emotional "
                        "intensity, names, and factual details. Add or omit nothing. Do not turn "
                        "ordinary psychological expressions into diagnostic terms. Use natural "
                        "spoken language that is easy for speech synthesis to read. Return only "
                        "the translation without commentary."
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
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=self.timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
        translated = result["choices"][0]["message"].get("content")
        if not translated or not translated.strip():
            raise RuntimeError("Translation provider returned empty content")
        return translated.strip()


class FasterWhisperJapaneseASR:
    """CPU-first Japanese ASR. Model loading is lazy and never happens on import."""

    def __init__(self, model_name: str = "small", device: str = "cpu", compute_type: str = "int8"):
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(self.model_name, device=self.device, compute_type=self.compute_type)
        return self._model

    def transcribe(self, pcm: np.ndarray, sample_rate: int) -> str:
        audio = resample_audio(pcm, sample_rate, 16_000)
        segments, _ = self._get_model().transcribe(audio, language="ja", vad_filter=True, beam_size=3)
        text = "".join(segment.text for segment in segments).strip()
        if not text:
            raise RuntimeError("Japanese ASR returned no text")
        return text


class MmsSpeechSynthesizer:
    """CPU VITS synthesizer backed by a Hugging Face MMS-TTS repository."""

    def __init__(self, repo_id: str, device: str = "cpu"):
        self.repo_id = repo_id
        self.device = device
        self._tokenizer = None
        self._model = None

    def _load(self):
        if self._model is None:
            from transformers import AutoTokenizer, VitsModel

            self._tokenizer = AutoTokenizer.from_pretrained(self.repo_id)
            self._model = VitsModel.from_pretrained(self.repo_id).to(self.device).eval()
        return self._tokenizer, self._model

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        import torch

        tokenizer, model = self._load()
        inputs = tokenizer(text, return_tensors="pt")
        inputs = {key: value.to(self.device) for key, value in inputs.items()}
        with torch.no_grad():
            waveform = model(**inputs).waveform[0].detach().cpu().float().numpy()
        return waveform, int(model.config.sampling_rate)


class MoshiRAGWebSocketClient:
    """Persistent single-user client for MoshiRAG's binary WebSocket protocol."""

    def __init__(
        self,
        url: str = "http://127.0.0.1:8999/api/chat",
        response_timeout: float = 30.0,
        response_idle: float = 2.0,
        trailing_silence: float = 1.2,
    ):
        self.url = url
        self.response_timeout = response_timeout
        self.response_idle = response_idle
        self.trailing_silence = trailing_silence
        self._session = None
        self._ws = None
        self._receiver = None
        self._text_queue: asyncio.Queue[str] = asyncio.Queue()
        self._lock = asyncio.Lock()

    async def _connect(self) -> None:
        if self._ws is not None and not self._ws.closed:
            return
        import aiohttp

        self._session = aiohttp.ClientSession()
        self._ws = await self._session.ws_connect(self.url, heartbeat=20)
        self._receiver = asyncio.create_task(self._receive_loop())

    async def _receive_loop(self) -> None:
        import aiohttp

        assert self._ws is not None
        async for message in self._ws:
            if message.type != aiohttp.WSMsgType.BINARY or not message.data:
                continue
            data = bytes(message.data)
            if data[0] == 7 and len(data) >= 3 and data[1] == 4:
                text = data[2:].decode("utf-8", errors="replace")
                if text and text not in {"[RET]", "[RET_FAILED]"}:
                    await self._text_queue.put(text)

    async def _send_pcm(self, pcm: np.ndarray, sample_rate: int) -> None:
        import sphn

        assert self._ws is not None
        audio = resample_audio(pcm, sample_rate, TARGET_SAMPLE_RATE)
        silence = np.zeros(round(self.trailing_silence * TARGET_SAMPLE_RATE), dtype=np.float32)
        audio = np.concatenate([audio, silence])
        writer = sphn.OpusStreamWriter(TARGET_SAMPLE_RATE)
        frame = 1_920
        for offset in range(0, audio.size, frame):
            encoded = writer.append_pcm(audio[offset : offset + frame])
            if len(encoded):
                await self._ws.send_bytes(b"\x01" + encoded)
            await asyncio.sleep(frame / TARGET_SAMPLE_RATE)

    async def ask(self, pcm: np.ndarray, sample_rate: int) -> str:
        async with self._lock:
            await self._connect()
            while not self._text_queue.empty():
                self._text_queue.get_nowait()
            await self._send_pcm(pcm, sample_rate)

            chunks: list[str] = []
            loop = asyncio.get_running_loop()
            deadline = loop.time() + self.response_timeout
            while loop.time() < deadline:
                timeout = self.response_idle if chunks else max(0.1, deadline - loop.time())
                try:
                    chunk = await asyncio.wait_for(self._text_queue.get(), timeout=timeout)
                except asyncio.TimeoutError:
                    if chunks:
                        break
                    raise RuntimeError("MoshiRAG returned no model text before timeout")
                chunks.append(chunk)
            response = "".join(chunks).strip()
            if not response:
                raise RuntimeError("MoshiRAG returned an empty response")
            return response

    async def close(self) -> None:
        if self._receiver is not None:
            self._receiver.cancel()
            await asyncio.gather(self._receiver, return_exceptions=True)
            self._receiver = None
        if self._ws is not None:
            await self._ws.close()
            self._ws = None
        if self._session is not None:
            await self._session.close()
            self._session = None


class TranslatedMoshiRAGPipeline:
    def __init__(
        self,
        asr: SpeechRecognizer,
        translator: Translator,
        english_tts: SpeechSynthesizer,
        japanese_tts: SpeechSynthesizer,
        moshi: MoshiAudioClient,
    ):
        self.asr = asr
        self.translator = translator
        self.english_tts = english_tts
        self.japanese_tts = japanese_tts
        self.moshi = moshi

    async def run_turn(self, japanese_wav: bytes) -> TranslatedTurn:
        japanese_pcm, japanese_rate = decode_wav(japanese_wav)
        transcript = await asyncio.to_thread(self.asr.transcribe, japanese_pcm, japanese_rate)
        english_query = await asyncio.to_thread(
            self.translator.translate, transcript, "Japanese", "English"
        )
        english_pcm, english_rate = await asyncio.to_thread(self.english_tts.synthesize, english_query)
        english_response = await self.moshi.ask(english_pcm, english_rate)
        japanese_response = await asyncio.to_thread(
            self.translator.translate, english_response, "English", "Japanese"
        )
        output_pcm, output_rate = await asyncio.to_thread(self.japanese_tts.synthesize, japanese_response)
        return TranslatedTurn(
            japanese_transcript=transcript,
            english_query=english_query,
            english_response=english_response,
            japanese_response=japanese_response,
            japanese_audio_wav=encode_wav(output_pcm, output_rate),
        )

    async def close(self) -> None:
        await self.moshi.close()
