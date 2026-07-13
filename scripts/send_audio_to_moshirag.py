"""Send a prepared English WAV to a running MoshiRAG WebSocket server."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from j_moshi_rag.audio_translation.moshirag_audio_client import (  # noqa: E402
    MockMoshiRAGAudioClient,
    RealMoshiRAGAudioClient,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--provider", choices=["mock", "real"], default="mock")
    parser.add_argument("--url", default="http://127.0.0.1:8998/api/chat")
    args = parser.parse_args()
    client = (
        MockMoshiRAGAudioClient()
        if args.provider == "mock"
        else RealMoshiRAGAudioClient(args.url)
    )
    client.send_audio(args.input)
    print(f"Sent: {args.input}")
    response = getattr(client, "response_text", None)
    if response:
        print(f"MoshiRAG text: {response}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
