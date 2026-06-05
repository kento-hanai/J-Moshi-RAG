from pathlib import Path

from j_moshi_rag import LocalJSONLRetriever


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "knowledge_ja.jsonl"


def test_local_jsonl_retriever_returns_reference_text_for_japanese_query():
    retriever = LocalJSONLRetriever(FIXTURE_PATH)

    references = retriever.search("不安で眠れない", top_k=2)

    assert references
    assert "不安で眠れないとき" in references[0]
    assert "呼吸をゆっくり整える" in references[0]


def test_local_jsonl_retriever_returns_scored_results_with_source_ids():
    retriever = LocalJSONLRetriever(FIXTURE_PATH)

    results = retriever.retrieve("不安で眠れない", top_k=1)

    assert results[0].source_id == "sleep-anxiety-001"
    assert results[0].score > 0
    assert results[0].metadata["topic"] == "sleep"
