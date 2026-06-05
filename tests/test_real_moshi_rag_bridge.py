from pathlib import Path

from j_moshi_rag import (
    MoshiRAGProtocol,
    build_mock_reference_llm_env,
    build_moshi_rag_bridge_plan,
    detect_moshi_rag_paths,
)


def test_real_moshi_rag_bridge_imports_and_builds_protocol_env():
    protocol = MoshiRAGProtocol()
    env = build_mock_reference_llm_env(base_url="http://127.0.0.1:5001/v1")

    assert protocol.reference_condition_name == "reference_with_time"
    assert env["LLM_BASE_URL"] == "http://127.0.0.1:5001/v1"
    assert env["LLM_MODEL_NAME"] == "j-moshi-rag-llm-search"
    assert env["LLM_API_KEY"] == "dummy"


def test_detect_moshi_rag_paths_when_third_party_exists():
    paths = detect_moshi_rag_paths(Path("third_party") / "moshi-rag")

    if paths.exists:
        existing = paths.existing_paths()
        assert "rust_rag_manager" in existing
        assert "rust_stream_both" in existing
        assert "python_reference_encoder_server" in existing


def test_detect_moshi_rag_paths_when_missing_does_not_fail(tmp_path):
    paths = detect_moshi_rag_paths(tmp_path / "missing-moshi-rag")
    plan = build_moshi_rag_bridge_plan(tmp_path / "missing-moshi-rag")

    assert paths.exists is False
    assert paths.existing_paths() == {}
    assert plan.can_wire_reference_llm is False
    assert plan.can_wire_reference_encoder is False


def test_bridge_plan_reports_reference_llm_boundary_if_present():
    plan = build_moshi_rag_bridge_plan(Path("third_party") / "moshi-rag")

    if plan.paths.exists:
        assert plan.can_wire_reference_llm is True
        assert plan.mock_reference_llm_env["LLM_BASE_URL"].endswith("/v1")
