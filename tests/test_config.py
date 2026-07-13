from pathlib import Path

from j_moshi_rag import load_config


def test_load_config_reads_hf_repo_id_without_loading_real_model(monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "test-token")

    config = load_config(Path("configs/j_moshi_rag.yaml"))

    assert config.j_moshi.hf_repo_id == "nu-dialogue/j-moshi-ext"
    assert config.j_moshi.load_real_model is False
    assert config.j_moshi.hf_token == "test-token"
    assert config.retrieval.knowledge_path.name == "knowledge_papers_ja.jsonl"
    assert config.retrieval.top_k == 2
    assert config.rag.backend == "llm_search"
    assert config.rag.llm_provider == "mock"
    assert config.rag.max_reference_chars == 600
