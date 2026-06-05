"""Run a local MoshiRAG adapter HTTP server.

The server is mock-first and uses only the Python standard library. It exposes
the local demo endpoints (`/health`, `/retrieve`) plus OpenAI-compatible
reference LLM endpoints for real MoshiRAG wiring.
"""

from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from j_moshi_rag import LLMSearchBackend, MoshiRAGAdapter, MoshiRAGChatCompletionsAdapter


def build_adapters(provider: str) -> tuple[MoshiRAGAdapter, MoshiRAGChatCompletionsAdapter]:
    backend = LLMSearchBackend.from_provider_name(
        provider,
        max_reference_chars=600,
        retrieve_after_turn=1,
    )
    retrieve_adapter = MoshiRAGAdapter(
        backend=backend,
        backend_name="llm_search",
        provider_name=provider,
    )
    chat_adapter = MoshiRAGChatCompletionsAdapter(backend)
    return retrieve_adapter, chat_adapter


def create_handler(
    retrieve_adapter: MoshiRAGAdapter,
    chat_adapter: MoshiRAGChatCompletionsAdapter,
) -> type[BaseHTTPRequestHandler]:
    class MoshiRAGAdapterHandler(BaseHTTPRequestHandler):
        server_version = "JMoshiRAGAdapter/0.1"

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send_json(200, retrieve_adapter.health())
                return
            self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            payload = self._read_json()
            if self.path == "/retrieve":
                self._send_json(200, retrieve_adapter.retrieve(payload))
                return
            if self.path in {"/v1/chat/completions", "/chat/completions"}:
                self._send_json(200, chat_adapter.chat_completions(payload))
                return
            self._send_json(404, {"error": "not_found"})

        def log_message(self, format: str, *args: Any) -> None:
            sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

        def _read_json(self) -> dict[str, object]:
            content_length = int(self.headers.get("Content-Length", "0") or "0")
            if content_length <= 0:
                return {}
            raw_body = self.rfile.read(content_length).decode("utf-8")
            try:
                data = json.loads(raw_body)
            except json.JSONDecodeError:
                return {}
            return data if isinstance(data, dict) else {}

        def _send_json(self, status_code: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return MoshiRAGAdapterHandler


def create_server(
    *,
    host: str = "127.0.0.1",
    port: int = 5001,
    provider: str = "mock",
) -> ThreadingHTTPServer:
    retrieve_adapter, chat_adapter = build_adapters(provider)
    handler = create_handler(retrieve_adapter, chat_adapter)
    return ThreadingHTTPServer((host, port), handler)


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5001)
    parser.add_argument("--provider", default="mock")
    args = parser.parse_args(argv)

    server = create_server(host=args.host, port=args.port, provider=args.provider)
    print(
        f"MoshiRAG adapter server running at http://{args.host}:{args.port} "
        f"(provider={args.provider})",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping MoshiRAG adapter server.", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
