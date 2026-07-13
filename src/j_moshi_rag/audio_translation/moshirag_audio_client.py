"""Confirmed MoshiRAG WebSocket audio-input boundary."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Protocol

from j_moshi_rag.translated_moshirag import MoshiRAGWebSocketClient, decode_wav

from .audio_format import validate_wav


class MoshiRAGAudioClient(Protocol):
    def send_audio(self, audio_path: Path) -> None: ...


class MockMoshiRAGAudioClient:
    def __init__(self):
        self.sent_paths: list[Path] = []

    def send_audio(self, audio_path: Path) -> None:
        validate_wav(audio_path)
        self.sent_paths.append(Path(audio_path))


class RealMoshiRAGAudioClient:
    """Send a WAV as Opus-framed audio to the confirmed `/api/chat` WebSocket."""

    def __init__(self, url: str = "http://127.0.0.1:8998/api/chat"):
        self.url = url
        self.response_text: str | None = None

    async def _send(self, audio_path: Path) -> None:
        data = Path(audio_path).read_bytes()
        pcm, sample_rate = decode_wav(data)
        client = MoshiRAGWebSocketClient(url=self.url)
        try:
            self.response_text = await client.ask(pcm, sample_rate)
        finally:
            await client.close()

    def send_audio(self, audio_path: Path) -> None:
        validate_wav(audio_path)
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            asyncio.run(self._send(Path(audio_path)))
            return
        raise RuntimeError("send_audio must be called outside an active asyncio event loop")
