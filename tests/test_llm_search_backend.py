from j_moshi_rag import (
    LLMSearchBackend,
    LLMSearchRequest,
    MockLLMSearchProvider,
    OpenAILLMSearchProvider,
)


def test_llm_search_backend_returns_reference_text_with_mock_provider():
    backend = LLMSearchBackend(
        provider=MockLLMSearchProvider(),
        max_reference_chars=80,
        retrieve_after_turn=1,
    )
    request = LLMSearchRequest(
        session_id="test-user",
        turn_index=3,
        conversation=[
            {"role": "user", "content": "最近、不安で眠れないです"},
            {"role": "assistant", "content": "眠れないほど不安なんですね。"},
            {"role": "user", "content": "明日の発表のことを考えると止まらなくなります"},
        ],
    )

    result = backend.search(request)

    assert result.should_retrieve is True
    assert result.query == "発表前 不安 反すう思考 対処"
    assert "発表前の不安" in result.reference_text
    assert len(result.reference_text) <= 80
    assert result.references[0].source == "llm_search"


def test_llm_search_backend_can_skip_before_retrieve_turn():
    backend = LLMSearchBackend(
        provider=MockLLMSearchProvider(),
        retrieve_after_turn=3,
    )

    result = backend.search(
        LLMSearchRequest.from_user_text("最近、不安で眠れないです", turn_index=1)
    )

    assert result.should_retrieve is False
    assert result.reference_text == ""


def test_openai_provider_generates_moshirag_reference_without_real_api(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    calls = []

    def fake_transport(url, headers, payload, timeout):
        calls.append((url, headers, payload, timeout))
        return {
            "choices": [
                {"message": {"content": "発表前の不安が続いている。まず状況を一つ確認する。"}}
            ]
        }

    provider = OpenAILLMSearchProvider(
        base_url="https://example.invalid/v1",
        model="test-model",
        transport=fake_transport,
    )
    result = provider.search(
        LLMSearchRequest.from_user_text("明日の発表が不安です", session_id="test")
    )

    assert result.should_retrieve is True
    assert result.reference_text.startswith("発表前の不安")
    assert result.references[0].source == "openai:test-model"
    assert calls[0][0] == "https://example.invalid/v1/chat/completions"
    assert calls[0][1]["Authorization"] == "Bearer test-key"
    assert "明日の発表が不安です" in calls[0][2]["messages"][1]["content"]


def test_openai_provider_requires_environment_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = OpenAILLMSearchProvider(transport=lambda *_: {})

    try:
        provider.search(LLMSearchRequest.from_user_text("不安です"))
    except RuntimeError as exc:
        assert "OPENAI_API_KEY" in str(exc)
    else:
        raise AssertionError("missing API key should fail before an external request")
