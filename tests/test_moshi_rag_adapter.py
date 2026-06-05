from j_moshi_rag import (
    LLMSearchBackend,
    MockLLMSearchProvider,
    MoshiRAGAdapter,
    MoshiRAGChatCompletionsAdapter,
)


def test_moshi_rag_adapter_returns_retrieve_response_shape():
    adapter = MoshiRAGAdapter(
        LLMSearchBackend(provider=MockLLMSearchProvider(), retrieve_after_turn=1)
    )

    response = adapter.retrieve(
        {
            "session_id": "test-user",
            "conversation": [
                {"role": "user", "content": "最近不安で眠れないです"},
            ],
        }
    )

    assert "不安で眠れない状態" in response["reference_text"]
    assert response["references"][0]["title"] == "LLM-generated counseling reference"
    assert response["references"][0]["source"] == "llm_search"


def test_moshi_rag_adapter_health():
    adapter = MoshiRAGAdapter(LLMSearchBackend(provider=MockLLMSearchProvider()))

    assert adapter.health() == {
        "status": "ok",
        "backend": "llm_search",
        "provider": "mock",
    }


def test_moshi_rag_chat_completions_adapter_returns_openai_compatible_shape():
    adapter = MoshiRAGChatCompletionsAdapter(
        LLMSearchBackend(provider=MockLLMSearchProvider(), retrieve_after_turn=1)
    )

    response = adapter.chat_completions(
        {
            "model": "mock-reference-llm",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {
                    "role": "user",
                    "content": "Human: 最近不安で眠れないです\nReference:",
                },
            ],
        }
    )

    assert response["object"] == "chat.completion"
    assert response["model"] == "mock-reference-llm"
    content = response["choices"][0]["message"]["content"]
    assert "不安で眠れない状態" in content
