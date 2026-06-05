import importlib.util
import json
import threading
from pathlib import Path
from urllib.request import Request, urlopen


SCRIPT_PATH = Path(__file__).parents[1] / "scripts" / "run_moshi_rag_adapter_server.py"


def load_server_module():
    spec = importlib.util.spec_from_file_location("run_moshi_rag_adapter_server", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_server_module_import_does_not_start_server():
    module = load_server_module()

    assert hasattr(module, "create_server")
    assert hasattr(module, "main")


def test_server_health_endpoint_returns_backend_metadata():
    module = load_server_module()
    server = module.create_server(host="127.0.0.1", port=0, provider="mock")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        with urlopen(f"http://{host}:{port}/health", timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert payload == {
        "status": "ok",
        "backend": "llm_search",
        "provider": "mock",
    }


def test_server_retrieve_endpoint_returns_reference_text():
    module = load_server_module()
    server = module.create_server(host="127.0.0.1", port=0, provider="mock")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        body = json.dumps(
            {
                "session_id": "test-user",
                "conversation": [{"role": "user", "content": "最近、不安で眠れません"}],
            },
            ensure_ascii=False,
        ).encode("utf-8")
        request = Request(
            f"http://{host}:{port}/retrieve",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert "不安で眠れない状態" in payload["reference_text"]
    assert payload["references"][0]["source"] == "llm_search"


def test_mock_provider_server_adapters_do_not_need_external_api(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    module = load_server_module()
    retrieve_adapter, _ = module.build_adapters("mock")

    health = retrieve_adapter.health()
    retrieve_response = retrieve_adapter.retrieve(
        {
            "session_id": "test-user",
            "conversation": [{"role": "user", "content": "最近、不安で眠れません"}],
        }
    )

    assert health["status"] == "ok"
    assert health["provider"] == "mock"
    assert "不安で眠れない状態" in retrieve_response["reference_text"]
