import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_translated_moshirag_gateway.py"


def load_script():
    spec = importlib.util.spec_from_file_location("translated_gateway_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_gateway_parser_is_mock_first():
    module = load_script()
    args = module.build_parser().parse_args([])

    assert args.provider == "mock"
    assert args.port == 5011
    assert args.moshirag_url == "http://127.0.0.1:8999/api/chat"


def test_mock_gateway_source_exposes_ui_and_expected_routes_without_web_dependencies():
    module = load_script()
    args = module.build_parser().parse_args(["--provider", "mock"])
    pipeline = module.build_pipeline(args)
    source = SCRIPT.read_text(encoding="utf-8")

    assert pipeline is not None
    assert '@app.get("/health")' in source
    assert '@app.post("/turn")' in source
    assert "録音開始" in module.HTML
