from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from scripts.check_jmoshi_rag_integration import main, run_checks, wait_for_checks
from scripts.run_jmoshi_rag_prototype import create_handler
from j_moshi_rag import JMoshiRAGPrototype, LocalJSONLRetriever


FIXTURE = "tests/fixtures/knowledge_ja.jsonl"


class FakeJMoshiHealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/health":
            body = b'{"status":"ok"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        return


class FakeJMoshiRootOnlyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/health":
            self.send_response(404)
            self.end_headers()
            return
        if self.path == "/":
            body = b"<!doctype html><html><body>J-Moshi</body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        return


def _start_server(handler):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _stop_server(server, thread):
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def test_integration_checker_passes_against_local_servers():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)
    rag_server, rag_thread = _start_server(create_handler(prototype))
    jmoshi_server, jmoshi_thread = _start_server(FakeJMoshiHealthHandler)
    try:
        rag_url = f"http://127.0.0.1:{rag_server.server_address[1]}"
        jmoshi_url = f"http://127.0.0.1:{jmoshi_server.server_address[1]}"

        results = run_checks(
            rag_url=rag_url,
            jmoshi_url=jmoshi_url,
            query="最近、不安で眠れません",
            timeout=5,
        )
    finally:
        _stop_server(rag_server, rag_thread)
        _stop_server(jmoshi_server, jmoshi_thread)

    assert all(result.ok for result in results)


def test_integration_checker_accepts_jmoshi_root_when_api_health_is_missing():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)
    rag_server, rag_thread = _start_server(create_handler(prototype))
    jmoshi_server, jmoshi_thread = _start_server(FakeJMoshiRootOnlyHandler)
    try:
        rag_url = f"http://127.0.0.1:{rag_server.server_address[1]}"
        jmoshi_url = f"http://127.0.0.1:{jmoshi_server.server_address[1]}"

        results = run_checks(
            rag_url=rag_url,
            jmoshi_url=jmoshi_url,
            query="最近、不安で眠れません",
            timeout=5,
        )
    finally:
        _stop_server(rag_server, rag_thread)
        _stop_server(jmoshi_server, jmoshi_thread)

    assert all(result.ok for result in results)
    assert results[-1].detail.endswith("served J-Moshi UI")


def test_integration_checker_can_skip_jmoshi():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)
    rag_server, rag_thread = _start_server(create_handler(prototype))
    try:
        rag_url = f"http://127.0.0.1:{rag_server.server_address[1]}"
        results = run_checks(
            rag_url=rag_url,
            jmoshi_url="http://127.0.0.1:1",
            query="最近、不安で眠れません",
            timeout=5,
            skip_jmoshi=True,
        )
    finally:
        _stop_server(rag_server, rag_thread)

    assert [result.name for result in results] == ["RAG health", "RAG chat", "Integrated UI"]
    assert all(result.ok for result in results)


def test_integration_checker_wait_returns_when_ready():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)
    rag_server, rag_thread = _start_server(create_handler(prototype))
    jmoshi_server, jmoshi_thread = _start_server(FakeJMoshiHealthHandler)
    try:
        rag_url = f"http://127.0.0.1:{rag_server.server_address[1]}"
        jmoshi_url = f"http://127.0.0.1:{jmoshi_server.server_address[1]}"

        results = wait_for_checks(
            rag_url=rag_url,
            jmoshi_url=jmoshi_url,
            query="最近、不安で眠れません",
            timeout=5,
            wait_seconds=1,
            interval_seconds=0.1,
        )
    finally:
        _stop_server(rag_server, rag_thread)
        _stop_server(jmoshi_server, jmoshi_thread)

    assert all(result.ok for result in results)


def test_integration_checker_main_accepts_wait_arguments():
    prototype = JMoshiRAGPrototype(LocalJSONLRetriever(FIXTURE), top_k=1)
    rag_server, rag_thread = _start_server(create_handler(prototype))
    try:
        rag_url = f"http://127.0.0.1:{rag_server.server_address[1]}"
        code = main(
            [
                "--rag-url",
                rag_url,
                "--jmoshi-url",
                "http://127.0.0.1:1",
                "--skip-jmoshi",
                "--wait",
                "1",
                "--interval",
                "0.1",
            ]
        )
    finally:
        _stop_server(rag_server, rag_thread)

    assert code == 0
