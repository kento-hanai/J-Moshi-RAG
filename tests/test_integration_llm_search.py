from j_moshi_rag import (
    ConfigurableRAGPipeline,
    LLMSearchBackend,
    MockJMoshiAdapter,
    MockLLMSearchProvider,
)


def test_configurable_pipeline_runs_llm_search_backend():
    pipeline = ConfigurableRAGPipeline(
        backend="llm_search",
        llm_search_backend=LLMSearchBackend(
            provider=MockLLMSearchProvider(),
            retrieve_after_turn=1,
        ),
        j_moshi_adapter=MockJMoshiAdapter(),
    )

    result = pipeline.run(
        "最近、不安で眠れません",
        conversation=[{"role": "user", "content": "最近、不安で眠れません"}],
        turn_index=1,
    )

    assert "眠れないくらい不安" in result.answer
    assert result.references[0].source_id == "llm_search"
    assert "不安で眠れない状態" in result.prompt
